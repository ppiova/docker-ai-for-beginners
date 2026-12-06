<#
  Lesson 02 - Lab 1 in one go: sandbox isolation + network policy.
  Uses the `shell` agent, so no API key is needed.
  Usage (from the repository root): .\02-first-sandbox\code\policy-lab.ps1
#>
$ErrorActionPreference = 'Stop'
$Sandbox = 'policy-demo'
$Workspace = Join-Path (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path 'sample-app'

function Step([string]$Message) { Write-Host "`n> $Message" -ForegroundColor Blue }
# Final HTTP status. The first line of `curl -I` is the proxy's and says 200 even
# when the request is blocked.
function Get-Status {
    $code = sbx exec $Sandbox '--' curl -s -o /dev/null -m 20 -w '%{http_code}' @args
    Write-Host "$code"
}
function Wait-Enter { try { [void](Read-Host '  (press Enter to continue)') } catch { Write-Verbose 'no input' } }

# Never touch a sandbox this script did not create.
$existing = @(sbx ls --quiet)
if ($LASTEXITCODE -ne 0) { throw 'sbx ls failed (did you run sbx login?)' }
if ($existing -ccontains $Sandbox) {
    throw "Sandbox '$Sandbox' already exists. Remove it yourself (sbx rm $Sandbox) and run this again."
}

Step "Creating sandbox '$Sandbox' for $Workspace"
sbx create --name $Sandbox shell $Workspace
if ($LASTEXITCODE -ne 0) { throw 'sbx create failed' }
try {
    sbx ls; Wait-Enter
    Step 'Inside the sandbox: a different machine'
    sbx exec $Sandbox '--' sh -c 'pwd; echo $HOME; ls'; Wait-Enter
    Step 'Private Docker daemon (empty, not your host''s)'
    sbx exec $Sandbox '--' docker ps; Wait-Enter
    Step 'example.com has no rule: blocked (403)'
    Get-Status https://example.com; Wait-Enter
    Step 'Allow example.com for this sandbox only (200)'
    sbx policy allow network --sandbox $Sandbox example.com
    Get-Status https://example.com; Wait-Enter
    Step 'Deny registry.npmjs.org for this sandbox (deny always wins)'
    sbx policy deny network --sandbox $Sandbox registry.npmjs.org
    sbx policy check network --sandbox $Sandbox registry.npmjs.org; Wait-Enter
    Step 'HTTP rule: POST to example.com blocked (403), GET still works (200)'
    sbx policy deny network --sandbox $Sandbox example.com --method POST
    Write-Host 'POST:'; Get-Status -X POST https://example.com
    Write-Host 'GET:'; Get-Status https://example.com; Wait-Enter
    Step 'What Balanced allows without any rule of yours'
    foreach ($h in 'gist.github.com', 'storage.googleapis.com', 'pastebin.com') { sbx policy check network --sandbox $Sandbox $h }
    Wait-Enter
    Step 'Rules you added for this sandbox'
    sbx policy ls $Sandbox --wide --created-via added; Wait-Enter
    Step 'Network log: everything the sandbox tried to reach'
    sbx policy log $Sandbox
}
finally {
    Step "Cleaning up: removing $Sandbox (its rules go with it)"
    sbx rm --force $Sandbox
}
