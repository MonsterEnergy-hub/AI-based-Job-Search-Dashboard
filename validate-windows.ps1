param(
    [Parameter(Mandatory = $true)]
    [string]$TargetScript
)

$ErrorActionPreference = "Stop"
$ResolvedScript = (Resolve-Path -LiteralPath $TargetScript).Path
$Tokens = $null
$ParseErrors = $null

[System.Management.Automation.Language.Parser]::ParseFile(
    $ResolvedScript,
    [ref]$Tokens,
    [ref]$ParseErrors
) | Out-Null

if ($ParseErrors.Count -gt 0) {
    foreach ($ParseError in $ParseErrors) {
        $Line = $ParseError.Extent.StartLineNumber
        $Column = $ParseError.Extent.StartColumnNumber
        Write-Host ("Syntaxfehler in Zeile {0}, Spalte {1}: {2}" -f $Line, $Column, $ParseError.Message) -ForegroundColor Red
    }
    exit 1
}

Write-Host "PowerShell-Syntaxpruefung erfolgreich." -ForegroundColor Green
exit 0
