<#
Deploy Agent Learn to Azure Container Apps (scale to zero, within the free monthly allowance).

One container (Flask API + built React app, public on 443 -> 8000), 0.5 vCPU / 1 GiB, 0 to 1 copies.
It must stay at one copy, because the AI spending reservation is held in memory.
It runs in an existing Container Apps environment (default: cae-docsense in rg-docsense); nothing else there is changed.

Subscription safety: AZURE_SUBSCRIPTION_ID must be set in .env.deploy. It is passed to every az call, the CLI's default
subscription is never used or changed, and the script stops unless the environment exists in that subscription.

Secrets go from .env.deploy (git-ignored) into Container App secrets via a temporary parameters file that is deleted
afterwards. Nothing secret is printed.

  powershell -File infra/deploy/azure_deploy.ps1 -Tag <image tag> -Check   # validation only; creates nothing
  powershell -File infra/deploy/azure_deploy.ps1 -Tag <image tag>          # deploy
#>
param(
  [Parameter(Mandatory = $true)][string]$Tag,
  [string]$AppName = "agent-learn",          # first part of the public web address
  [string]$Location = "eastus2",
  [string]$Group = "rg-docsense",
  [string]$Environment = "cae-docsense",
  [string]$Image = "ghcr.io/pallavijain777/agent-learn",
  [switch]$Check
)
$ErrorActionPreference = "Stop"
$root = Resolve-Path "$PSScriptRoot\..\.."
$envFile = Join-Path $root ".env.deploy"
if (-not (Test-Path $envFile)) { throw "Missing .env.deploy (see infra/deploy/README.md)." }

$cfg = @{}
foreach ($line in Get-Content $envFile) {
  if ($line -match '^\s*([A-Z0-9_]+)\s*=\s*(.*)$') { $cfg[$matches[1]] = $matches[2].Trim().Trim('"').Trim("'") }
}
$sub = $cfg.AZURE_SUBSCRIPTION_ID
if ($sub -notmatch '^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$') { throw "Set AZURE_SUBSCRIPTION_ID in .env.deploy to the subscription's id." }
if (-not $cfg.DATABASE_URL -or -not $cfg.SECRET_KEY) { throw "Set DATABASE_URL and SECRET_KEY in .env.deploy." }

$found = az resource list --subscription $sub -g $Group --resource-type Microsoft.App/managedEnvironments --query "[?name=='$Environment'].name" -o tsv
if ($LASTEXITCODE -ne 0) { throw "Can't read $Group in that subscription. Run 'az login', and check it is the right one." }
if ("$found".Trim() -ne $Environment) { throw "$Environment is not in that subscription. Stopping: this looks like the wrong one." }
Write-Host "Subscription check passed ($Environment found)"

$params = @{
  '$schema' = "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#"
  contentVersion = "1.0.0.0"
  parameters = @{
    location        = @{ value = $Location }
    appName         = @{ value = $AppName }
    environmentName = @{ value = $Environment }
    image           = @{ value = "${Image}:$Tag" }
    databaseUrl     = @{ value = $cfg.DATABASE_URL }
    secretKey       = @{ value = $cfg.SECRET_KEY }
    anthropicApiKey = @{ value = "$($cfg.ANTHROPIC_API_KEY)" }
  }
}
if ($cfg.AI_MODEL) { $params.parameters.aiModel = @{ value = $cfg.AI_MODEL } }
if ($cfg.DAILY_AI_BUDGET_USD) { $params.parameters.dailyBudgetUsd = @{ value = $cfg.DAILY_AI_BUDGET_USD } }

$template = Join-Path $PSScriptRoot "containerapp.json"
$name = "agent-learn-$Tag"
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("agent-learn-params-" + [guid]::NewGuid().ToString("N") + ".json")
try {
  [IO.File]::WriteAllText($tmp, ($params | ConvertTo-Json -Depth 5), (New-Object System.Text.UTF8Encoding($false)))
  if ($Check) {
    az deployment group validate --subscription $sub -g $Group --template-file $template --parameters "@$tmp" -o none
    if ($LASTEXITCODE -ne 0) { throw "Template validation failed" }
    Write-Host "Template is valid. Nothing was created."
    return
  }
  Write-Host "Container app $AppName in $Environment (image tag $Tag)"
  # Incremental: anything else in the group is left alone.
  az deployment group create --mode Incremental --subscription $sub -g $Group -n $name --template-file $template --parameters "@$tmp" -o none
  if ($LASTEXITCODE -ne 0) { throw "Deployment failed" }
} finally { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }

Write-Host ("URL: " + (az deployment group show --subscription $sub -g $Group -n $name --query properties.outputs.url.value -o tsv))
