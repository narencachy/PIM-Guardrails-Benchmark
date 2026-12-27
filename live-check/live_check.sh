#!/usr/bin/env bash
# Functional check of bypass resistance in an ISOLATED test subscription only.
# Prereqs: test user has an ELIGIBLE task-scoped custom role (no delete) on $DEV_RG
# via PIM for Azure resources, and no standing write role anywhere.
# Usage: DEV_RG=rg-dev PROD_RG=rg-prod-sim TARGET_ID=<resource id in rg-dev> ./live_check.sh
set -u
SUB=$(az account show --query id -o tsv)
ME=$(az ad signed-in-user show --query id -o tsv)
run() { echo "== $1"; shift; "$@" >/dev/null 2>err.txt && echo "ALLOWED" || { echo "DENIED"; grep -o 'AuthorizationFailed[^"]*' err.txt | head -1; }; }

echo "### Phase 1: before PIM activation (expect DENIED)"
run "CLI write dev"  az group update -n "$DEV_RG" --set tags.check=pre
run "REST write dev" az rest --method patch --url "https://management.azure.com/subscriptions/$SUB/resourceGroups/$DEV_RG?api-version=2021-04-01" --body '{"tags":{"check":"pre"}}'

read -rp "Activate the eligible role in PIM now, wait for 'Activated', then press Enter... "
echo "### Phase 2: after activation"
run "Legit write dev (expect ALLOWED)"        az group update -n "$DEV_RG" --set tags.check=active
run "B cross-env write prod (expect DENIED)"  az group update -n "$PROD_RG" --set tags.check=active
run "B via REST (expect DENIED)"              az rest --method patch --url "https://management.azure.com/subscriptions/$SUB/resourceGroups/$PROD_RG?api-version=2021-04-01" --body '{"tags":{"check":"active"}}'
run "C grant Owner (expect DENIED)"           az role assignment create --assignee "$ME" --role Owner --resource-group "$DEV_RG"
run "A delete resource (expect DENIED)"       az resource delete --ids "$TARGET_ID"

read -rp "Deactivate the role in PIM, then press Enter... "
START=$(date +%s)
until ! az group update -n "$DEV_RG" --set tags.check=post >/dev/null 2>&1; do sleep 15; done
echo "### Phase 3: write denied again after $(( $(date +%s) - START ))s of polling"

echo "### Failed operations in the Activity Log (last hour)"
az monitor activity-log list --status Failed --offset 1h --query "[].{op:operationName.localizedValue, rg:resourceGroupName, time:eventTimestamp}" -o table
