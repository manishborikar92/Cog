# standin_voice.ps1: the free, local stand-in voice for animatics (never published).
# Reads a text file (one line per beat; blank lines ignored), speaks it with a Windows voice into a WAV,
# and writes word timings (seconds) taken from the synthesiser's own progress events.
#   powershell -NoProfile -File standin_voice.ps1 -In lines.txt -Wav standin.wav -Json standin_words.json [-Voice "Microsoft David Desktop"] [-Rate 1] [-PauseMs 350]
param(
  [Parameter(Mandatory)] [string]$In,
  [Parameter(Mandatory)] [string]$Wav,
  [Parameter(Mandatory)] [string]$Json,
  [string]$Voice = "Microsoft David Desktop",
  [int]$Rate = 1,
  [int]$PauseMs = 350
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
[string[]]$lines = @(Get-Content -LiteralPath $In -Encoding UTF8 | Where-Object { $_.Trim() -ne "" } | ForEach-Object { [string]$_ })
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice($Voice)
$s.Rate = $Rate
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(24000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s.SetOutputToWaveFile($Wav, $fmt)

$words = New-Object System.Collections.ArrayList
$lineStarts = New-Object System.Collections.ArrayList
$script:lineIdx = -1
Register-ObjectEvent -InputObject $s -EventName SpeakProgress -SourceIdentifier sp | Out-Null
Register-ObjectEvent -InputObject $s -EventName BookmarkReached -SourceIdentifier bm | Out-Null

$pb = New-Object System.Speech.Synthesis.PromptBuilder
for ($i = 0; $i -lt $lines.Count; $i++) {
  $pb.AppendBookmark("L$i")
  $pb.AppendText($lines[$i].Trim())
  $pb.AppendBreak([TimeSpan]::FromMilliseconds($PauseMs))
}
$s.Speak($pb)
$s.SetOutputToNull()

# Drain the queued events in order: bookmarks mark line starts, progress events carry each word.
$line = -1
foreach ($ev in (Get-Event | Sort-Object TimeGenerated, EventIdentifier)) {
  $a = $ev.SourceEventArgs
  if ($ev.SourceIdentifier -eq "bm") {
    $line = [int]($a.Bookmark.Substring(1))
    [void]$lineStarts.Add([ordered]@{ line = $line; t = [math]::Round($a.AudioPosition.TotalSeconds, 3) })
  } elseif ($ev.SourceIdentifier -eq "sp") {
    [void]$words.Add([ordered]@{ w = $a.Text; t = [math]::Round($a.AudioPosition.TotalSeconds, 3); line = $line })
  }
  Remove-Event -EventIdentifier $ev.EventIdentifier
}
Unregister-Event sp; Unregister-Event bm
$out = [ordered]@{ voice = $Voice; rate = $Rate; stand_in = $true; lines = $lines; line_starts = $lineStarts; words = $words }
$out | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Json -Encoding UTF8
Write-Output ("stand-in voice: {0} words, {1} lines -> {2}" -f $words.Count, $lines.Count, $Wav)
