# Databricks notebook source
# MAGIC %md
# MAGIC # WC-01: Infrastructure — Unity Catalog & AI Gateway Provisioning
# MAGIC
# MAGIC Creates the `wealth_copilot_poc` schema and configures AI Gateway spend governance.

# COMMAND ----------

# MAGIC %pip install databricks-sdk>=0.44.0 -q
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

#!/usr/bin/env python3
"""
Provision Unity Catalog assets and Unity AI Gateway spend governance for the
Intelligent Wealth Co-Pilot POC.

WHAT THIS SCRIPT DOES
---------------------
1. Creates Unity Catalog schema ``wealth_copilot_poc`` (if missing).
2. Registers a baseline Unity AI Gateway spend policy (account budget) with a
   **$50 per-user** monthly alert for Unity AI Gateway usage (Beta capability).
3. Optionally tags a POC model-serving endpoint so spend rolls up to that budget.

AUTHENTICATION (pick one)
-------------------------
* **OAuth / CLI profile (recommended locally)**::
      databricks auth login --host https://YOUR_WORKSPACE.cloud.databricks.com
  The SDK reads the profile automatically (no token in code).

* **Environment variables** (CI/CD or automation)::
      export DATABRICKS_HOST="https://YOUR_WORKSPACE.cloud.databricks.com"
      export DATABRICKS_TOKEN="dapi..."          # PAT from User Settings → Developer
      export DATABRICKS_ACCOUNT_ID="..."        # Account console → Account ID

EXECUTION
---------
From the repository root after ``./scripts/setup_local_env.sh``::

    uv run python infrastructure/provision_unity_catalog_and_ai_governance.py

Dry-run (print planned actions only)::

    uv run python infrastructure/provision_unity_catalog_and_ai_governance.py --dry-run

NOTES ON "SERVICE POLICY" VS SPEND ALERTS
-----------------------------------------
Databricks uses **account budgets** scoped to **Unity AI Gateway** for per-user
AI spend alerts. MCP *service policies* (UC SQL functions) are separate. This
script implements the **cost / capacity baseline** via the Budgets API.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from typing import Any

from databricks.sdk import AccountClient, WorkspaceClient
from databricks.sdk.errors import ResourceAlreadyExists, ResourceConflict
from databricks.sdk.service import billing
from databricks.sdk.service.serving import (
    AiGatewayConfig,
    AiGatewayInferenceTableConfig,
    EndpointTag,
)

# ---------------------------------------------------------------------------
# POC constants — adjust to match your WealthCopilot_Spec.md naming
# ---------------------------------------------------------------------------
SCHEMA_NAME = "wealth_copilot_poc"
BUDGET_DISPLAY_NAME = "Intelligent Wealth Co-Pilot — Unity AI Gateway ($50/user)"
BUDGET_TAG_KEY = "project"
BUDGET_TAG_VALUE = "wealth-copilot"
PER_USER_SPEND_THRESHOLD_USD = "50"
POC_SERVING_ENDPOINT_NAME = "wealth-copilot-poc-gateway"

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _env(name: str, default: str | None = None) -> str | None:
    """Read configuration from environment (.env loaded via python-dotenv if present)."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    return os.environ.get(name, default)


def get_workspace_client() -> WorkspaceClient:
    """
  Build a WorkspaceClient.

  Inject credentials via:
    - DATABRICKS_HOST + DATABRICKS_TOKEN, or
    - ``databricks auth login`` profile (DATABRICKS_CONFIG_PROFILE).
  """
    host = _env("DATABRICKS_HOST")
    token = _env("DATABRICKS_TOKEN")
    if host and token:
        logger.info("Using WorkspaceClient from DATABRICKS_HOST + DATABRICKS_TOKEN")
        return WorkspaceClient(host=host, token=token)
    logger.info("Using WorkspaceClient from default Databricks CLI / SDK auth chain")
    return WorkspaceClient()


def get_account_client() -> AccountClient:
    """
  Build an AccountClient for account-level Budgets API calls.

  Requires DATABRICKS_ACCOUNT_ID (or SDK default account configuration).
  """
    account_id = _env("DATABRICKS_ACCOUNT_ID")
    host = _env("DATABRICKS_HOST")
    token = _env("DATABRICKS_TOKEN")
    if account_id and host and token:
        return AccountClient(host=host, account_id=account_id, token=token)
    if account_id:
        return AccountClient(account_id=account_id)
    return AccountClient()


def ensure_schema(
    workspace: WorkspaceClient,
    *,
    catalog_name: str,
    schema_name: str,
    dry_run: bool,
) -> None:
    """Create the POC Unity Catalog schema if it does not already exist."""
    full_name = f"{catalog_name}.{schema_name}"
    if dry_run:
        logger.info("[dry-run] Would create schema %s", full_name)
        return

    try:
        workspace.schemas.create(
            name=schema_name,
            catalog_name=catalog_name,
            comment=(
                "Intelligent Wealth Co-Pilot POC — governed tables, volumes, "
                "and AI inference logs."
            ),
        )
        logger.info("Created schema %s", full_name)
    except (ResourceAlreadyExists, ResourceConflict) as exc:
        logger.info("Schema %s already exists (%s)", full_name, exc.__class__.__name__)


def _budget_alert_emails() -> list[str]:
    raw = _env("BUDGET_ALERT_EMAILS", "platform-team@example.com") or ""
    return [e.strip() for e in raw.split(",") if e.strip()]


def _unity_ai_gateway_budget_payload(
    *,
    workspace_id: int | None,
    alert_emails: list[str],
) -> dict[str, Any]:
    """
  Build the REST payload for a Unity AI Gateway budget with a per-user threshold.

  The GA Budgets SDK types may lag the Unity AI Gateway Beta fields; this payload
  follows the Account Budgets API and documented console options:
    - Scope resource type to Unity AI Gateway
    - Per-user monthly spend alert at $50
    - Optional workspace + tag filters for the Wealth Co-Pilot POC
  """
    tag_filter = {
        "tags": [
            {
                "key": BUDGET_TAG_KEY,
                "value": {"operator": "IN", "values": [BUDGET_TAG_VALUE]},
            }
        ],
    }
    if workspace_id is not None:
        tag_filter["workspace_id"] = {"operator": "IN", "values": [workspace_id]}

    return {
        "budget": {
            "display_name": BUDGET_DISPLAY_NAME,
            # Unity AI Gateway product scope (Beta — confirm enum with your account API).
            "filter": {
                **tag_filter,
                "resource_types": {"operator": "IN", "values": ["UNITY_AI_GATEWAY"]},
            },
            "alert_configurations": [
                {
                    # Per-user spend threshold: each user gets a $50 monthly alert.
                    "evaluation_scope": "PER_USER",
                    "quantity_threshold": PER_USER_SPEND_THRESHOLD_USD,
                    "quantity_type": "LIST_PRICE_DOLLARS_USD",
                    "time_period": "MONTH",
                    "trigger_type": "CUMULATIVE_SPENDING_EXCEEDED",
                    "action_configurations": [
                        {
                            "action_type": "EMAIL_NOTIFICATION",
                            "target": email,
                        }
                        for email in alert_emails
                    ],
                }
            ],
        }
    }


def create_unity_ai_gateway_spend_service_policy(
    account: AccountClient,
    *,
    workspace_id: int | None,
    dry_run: bool,
) -> str | None:
    """
  Configure baseline Unity AI Gateway **spend governance** (per-user $50 alert).

  Tries the typed SDK first; falls back to raw REST when Unity AI Gateway Beta
  fields (resource_types, evaluation_scope) are not yet in the SDK release.
  """
    alert_emails = _budget_alert_emails()
    if dry_run:
        logger.info(
            "[dry-run] Would create Unity AI Gateway budget '%s' with $%s/user alerts to %s",
            BUDGET_DISPLAY_NAME,
            PER_USER_SPEND_THRESHOLD_USD,
            alert_emails,
        )
        return None

    # --- Attempt 1: SDK (shared threshold; tag-scoped to Wealth Co-Pilot project) ---
    try:
        created = account.budgets.create(
            budget=billing.CreateBudgetConfigurationBudget(
                display_name=BUDGET_DISPLAY_NAME,
                filter=billing.BudgetConfigurationFilter(
                    tags=[
                        billing.BudgetConfigurationFilterTagClause(
                            key=BUDGET_TAG_KEY,
                            value=billing.BudgetConfigurationFilterClause(
                                operator=billing.BudgetConfigurationFilterOperator.IN,
                                values=[BUDGET_TAG_VALUE],
                            ),
                        )
                    ],
                    workspace_id=(
                        billing.BudgetConfigurationFilterWorkspaceIdClause(
                            operator=billing.BudgetConfigurationFilterOperator.IN,
                            values=[workspace_id],
                        )
                        if workspace_id is not None
                        else None
                    ),
                ),
                alert_configurations=[
                    billing.CreateBudgetConfigurationBudgetAlertConfigurations(
                        time_period=billing.AlertConfigurationTimePeriod.MONTH,
                        quantity_type=billing.AlertConfigurationQuantityType.LIST_PRICE_DOLLARS_USD,
                        trigger_type=billing.AlertConfigurationTriggerType.CUMULATIVE_SPENDING_EXCEEDED,
                        quantity_threshold=PER_USER_SPEND_THRESHOLD_USD,
                        action_configurations=[
                            billing.CreateBudgetConfigurationBudgetActionConfigurations(
                                action_type=billing.ActionConfigurationType.EMAIL_NOTIFICATION,
                                target=email,
                            )
                            for email in alert_emails
                        ],
                    )
                ],
            )
        )
        budget_id = created.budget.budget_configuration_id
        logger.info(
            "Created account budget via SDK (id=%s). "
            "If per-user Unity AI Gateway scope is required, verify in Account Console → Usage → Budgets.",
            budget_id,
        )
        return budget_id
    except Exception as sdk_exc:  # noqa: BLE001 — fall through to REST for Beta fields
        logger.warning("SDK budget create did not succeed (%s); trying REST with Beta fields.", sdk_exc)

    # --- Attempt 2: REST with Unity AI Gateway + per-user evaluation scope ----------
    account_id = account.config.account_id or _env("DATABRICKS_ACCOUNT_ID")
    if not account_id:
        raise ValueError(
            "DATABRICKS_ACCOUNT_ID is required for account-level Unity AI Gateway budgets."
        )

    payload = _unity_ai_gateway_budget_payload(
        workspace_id=workspace_id,
        alert_emails=alert_emails,
    )
    path = f"/api/2.1/accounts/{account_id}/budgets"
    response = account.api_client.do("POST", path, body=payload)
    budget_id = response.get("budget", {}).get("budget_configuration_id")
    logger.info(
        "Created Unity AI Gateway spend policy via REST (budget_id=%s, per_user=$%s).",
        budget_id,
        PER_USER_SPEND_THRESHOLD_USD,
    )
    return budget_id


def configure_baseline_ai_gateway_endpoint(
    workspace: WorkspaceClient,
    *,
    catalog_name: str,
    schema_name: str,
    dry_run: bool,
) -> None:
    """
  Attach Unity AI Gateway settings to a POC serving endpoint.

  - Tags the endpoint for budget attribution (project=wealth-copilot).
  - Enables inference table logging into ``{catalog}.{schema}``.
  """
    if dry_run:
        logger.info(
            "[dry-run] Would configure AI Gateway on endpoint '%s' → %s.%s",
            POC_SERVING_ENDPOINT_NAME,
            catalog_name,
            schema_name,
        )
        return

    ai_gateway = AiGatewayConfig(
        inference_table_config=AiGatewayInferenceTableConfig(
            enabled=True,
            catalog_name=catalog_name,
            schema_name=schema_name,
            table_name_prefix="wealth_copilot_gateway",
        ),
    )
    tags = [
        EndpointTag(key=BUDGET_TAG_KEY, value=BUDGET_TAG_VALUE),
        EndpointTag(key="use_case", value="intelligent-wealth-copilot"),
    ]

    try:
        workspace.serving_endpoints.create_and_wait(
            name=POC_SERVING_ENDPOINT_NAME,
            description="POC endpoint for Intelligent Wealth Co-Pilot — Unity AI Gateway baseline.",
            ai_gateway=ai_gateway,
            tags=tags,
            # Wire foundation model / external model config in a follow-up change:
            # config=EndpointCoreConfigInput(...),
        )
        logger.info("Created serving endpoint '%s' with AI Gateway config.", POC_SERVING_ENDPOINT_NAME)
    except (ResourceAlreadyExists, ResourceConflict):
        workspace.serving_endpoints.put_ai_gateway(
            name=POC_SERVING_ENDPOINT_NAME,
            ai_gateway=ai_gateway,
        )
        logger.info(
            "Updated AI Gateway config on existing endpoint '%s'.", POC_SERVING_ENDPOINT_NAME
        )
    except Exception as exc:  # noqa: BLE001 — endpoint model config is added in a later sprint
        logger.warning(
            "Skipped serving endpoint '%s' (%s). "
            "Use --skip-endpoint or add model config, then re-run.",
            POC_SERVING_ENDPOINT_NAME,
            exc,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--catalog",
        default=_env("UNITY_CATALOG_NAME", "main"),
        help="Existing Unity Catalog name (default: env UNITY_CATALOG_NAME or 'main').",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Log planned changes without calling Databricks APIs.",
    )
    parser.add_argument(
        "--skip-endpoint",
        action="store_true",
        help="Only create schema + budget; skip serving endpoint configuration.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    catalog_name = args.catalog or "main"

    workspace = get_workspace_client()
    account = get_account_client()

    # Workspace ID helps scope the budget to the POC workspace (optional).
    workspace_id: int | None = None
    try:
        me = workspace.current_user.me()
        # Prefer explicit env override when automating across workspaces.
        ws_override = _env("DATABRICKS_WORKSPACE_ID")
        workspace_id = int(ws_override) if ws_override else getattr(me, "active_workspace_id", None)
    except Exception:  # noqa: BLE001
        logger.debug("Could not resolve workspace_id from current user.", exc_info=True)

    logger.info("Target catalog: %s | schema: %s", catalog_name, SCHEMA_NAME)

    ensure_schema(
        workspace,
        catalog_name=catalog_name,
        schema_name=SCHEMA_NAME,
        dry_run=args.dry_run,
    )

    budget_id = create_unity_ai_gateway_spend_service_policy(
        account,
        workspace_id=workspace_id,
        dry_run=args.dry_run,
    )

    if not args.skip_endpoint:
        configure_baseline_ai_gateway_endpoint(
            workspace,
            catalog_name=catalog_name,
            schema_name=SCHEMA_NAME,
            dry_run=args.dry_run,
        )

    summary = {
        "catalog": catalog_name,
        "schema": SCHEMA_NAME,
        "budget_id": budget_id,
        "per_user_threshold_usd": PER_USER_SPEND_THRESHOLD_USD,
        "budget_tag": f"{BUDGET_TAG_KEY}={BUDGET_TAG_VALUE}",
    }
    logger.info("Provisioning summary: %s", json.dumps(summary, indent=2))
    return 0


# COMMAND ----------
# Notebook entry point — detect Databricks environment via dbutils, not __name__
# (in Databricks notebooks __name__ == "__main__", so argparse guard is unreliable).

def _in_databricks() -> bool:
    """Return True when dbutils is available (running inside Databricks)."""
    try:
        _db = globals().get("dbutils") or __builtins__.__dict__.get("dbutils")  # type: ignore[union-attr]
        return _db is not None
    except Exception:
        return False


if _in_databricks():
    # ── Databricks notebook task path ──────────────────────────────────────
    _dbutils = globals().get("dbutils") or __builtins__.__dict__.get("dbutils")  # type: ignore[union-attr]

    try:
        _catalog = _dbutils.widgets.get("catalog")
    except Exception:
        _catalog = _env("UNITY_CATALOG_NAME", "main") or "main"
    try:
        _schema = _dbutils.widgets.get("schema")
    except Exception:
        _schema = SCHEMA_NAME

    _workspace = get_workspace_client()
    _account = get_account_client()

    _workspace_id: int | None = None
    try:
        _me = _workspace.current_user.me()
        _ws_override = _env("DATABRICKS_WORKSPACE_ID")
        _workspace_id = int(_ws_override) if _ws_override else getattr(_me, "active_workspace_id", None)
    except Exception:
        pass

    logger.info("Notebook run — catalog: %s | schema: %s", _catalog, _schema)

    ensure_schema(_workspace, catalog_name=_catalog, schema_name=_schema, dry_run=False)

    # Budget policy is account-level and optional — skip gracefully if no account ID.
    try:
        _budget_id = create_unity_ai_gateway_spend_service_policy(
            _account,
            workspace_id=_workspace_id,
            dry_run=False,
        )
    except Exception as _e:
        logger.warning("Budget policy skipped (account API unavailable): %s", _e)
        _budget_id = None

    import json as _json
    _summary = {
        "catalog": _catalog,
        "schema": _schema,
        "budget_id": _budget_id,
        "per_user_threshold_usd": PER_USER_SPEND_THRESHOLD_USD,
        "budget_tag": f"{BUDGET_TAG_KEY}={BUDGET_TAG_VALUE}",
    }
    logger.info("Provisioning complete: %s", _json.dumps(_summary, indent=2))
    print("Infrastructure provisioning complete.", _summary)

elif __name__ == "__main__":
    # ── Local CLI path ──────────────────────────────────────────────────────
    sys.exit(main())
