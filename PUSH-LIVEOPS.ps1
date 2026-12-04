param([string]$GitHubToken, [switch]$DryRun)

$RepoOrg = "mhafizhan-creator"
$RepoName = "liveops-orchestrator"

Write-Host "[Step 1] Generating SSH key..." -ForegroundColor Cyan
ssh-keygen -t ed25519 -C "git@github.com" $HOME/.ssh/liveops -N "" -q 2>$null
if ($LASTEXITCODE -ne 0 -and -not (Test-Path "$HOME/.ssh/liveops")) { throw "SSH key generation failed" }

Write-Host "[Step 2] Verifying files exist..." -ForegroundColor Cyan
if (-not (Test-Path "$HOME/.ssh/liveops")) { throw "SSH private key missing at $HOME/.ssh/liveops" }

Write-Host "[Step 3] Configuring Git..." -ForegroundColor Cyan
git config --global user.name "Muhammad Hafizhan"
git config --global user.email "hafizhan@liveops.local"
git config --global core.sshCommand "ssh -i $HOME/.ssh/liveops git@github.com"

Write-Host "[Step 4] Setting remote URL..." -ForegroundColor Cyan
git -C "$HOME/liveops-orchestrator" remote set-url origin "ssh://git@github.com/$RepoOrg/$RepoName.git"

Write-Host "[Step 5] Pushing to GitHub..." -ForegroundColor Cyan
git -C "$HOME/liveops-orchestrator" push -u origin main --tags 2>&1

Write-Host "[Done] Push attempted. If auth failed, run: ssh -T git@github.com" -ForegroundColor Green
