$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$localPythonEnvironment = Join-Path $projectRoot ".venv"
$deployTool = Join-Path $projectRoot ".venv\Scripts\pyside6-deploy.exe"
if (Test-Path -LiteralPath $deployTool) {
    $pythonEnvironment = $localPythonEnvironment
}
else {
    $deployCommand = Get-Command "pyside6-deploy" -ErrorAction SilentlyContinue
    if (-not $deployCommand -or -not $env:VIRTUAL_ENV) {
        throw "Activate a Python virtual environment with PySide6 installed, or install requirements.txt in the project .venv."
    }
    $deployTool = $deployCommand.Source
    $pythonEnvironment = $env:VIRTUAL_ENV
}

$stagingDirectory = Join-Path $env:TEMP ("polaris-build-" + [guid]::NewGuid().ToString("N"))
$outputDirectory = Join-Path $projectRoot "dist"
$outputBundle = Join-Path $outputDirectory "P.O.L.A.R.I.S.dist"
$environmentScripts = Split-Path -Parent $deployTool
$originalPath = $env:PATH
$originalVirtualEnvironment = $env:VIRTUAL_ENV

try {
    New-Item -ItemType Directory -Path $stagingDirectory | Out-Null
    Copy-Item -LiteralPath (Join-Path $projectRoot "main.py") -Destination $stagingDirectory
    Copy-Item -LiteralPath (Join-Path $projectRoot "database.py") -Destination $stagingDirectory
    Copy-Item -LiteralPath (Join-Path $projectRoot "system_controller.py") -Destination $stagingDirectory
    Copy-Item -LiteralPath (Join-Path $projectRoot "services") -Destination $stagingDirectory -Recurse
    Copy-Item -LiteralPath (Join-Path $projectRoot "pysidedeploy.spec") -Destination $stagingDirectory
    Copy-Item -LiteralPath (Join-Path $projectRoot "qml") -Destination $stagingDirectory -Recurse
    Copy-Item -LiteralPath (Join-Path $projectRoot "assets") -Destination $stagingDirectory -Recurse

    $specFile = Join-Path $stagingDirectory "pysidedeploy.spec"
    $specContents = Get-Content -LiteralPath $specFile -Raw
    $outputPathForSpec = $outputDirectory -replace "\\", "/"
    $specContents = [regex]::Replace(
        $specContents,
        "(?m)^exec_directory\s*=.*$",
        "exec_directory = $outputPathForSpec"
    )
    [System.IO.File]::WriteAllText(
        $specFile,
        $specContents,
        (New-Object System.Text.UTF8Encoding($false))
    )

    if (Test-Path -LiteralPath $outputBundle) {
        Remove-Item -LiteralPath $outputBundle -Recurse -Force
    }

    $env:PATH = $environmentScripts + ";" + $env:PATH
    $env:VIRTUAL_ENV = $pythonEnvironment
    Push-Location $stagingDirectory
    try {
        & $deployTool --config-file $specFile --mode standalone
        if ($LASTEXITCODE -ne 0) {
            throw "PySide6 deployment failed with exit code $LASTEXITCODE."
        }
    }
    finally {
        Pop-Location
    }
}
finally {
    $env:PATH = $originalPath
    $env:VIRTUAL_ENV = $originalVirtualEnvironment
    if (Test-Path -LiteralPath $stagingDirectory) {
        Remove-Item -LiteralPath $stagingDirectory -Recurse -Force
    }
}

$sourceExecutable = Join-Path $outputBundle "main.exe"
$namedExecutable = Join-Path $outputBundle "P.O.L.A.R.I.S.exe"
if (-not (Test-Path -LiteralPath $sourceExecutable)) {
    throw "Deployment completed without producing the expected Windows executable."
}

Move-Item -LiteralPath $sourceExecutable -Destination $namedExecutable
Write-Output "P.O.L.A.R.I.S executable created at $namedExecutable"
