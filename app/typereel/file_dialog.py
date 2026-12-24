"""Windows file dialogs shared by video and project selection."""
import os
import subprocess

from .media import FLAGS


def choose_file(title, file_filter, save=False, suggested_name=''):
    if os.name != "nt":
        raise ValueError("File selection requires Windows.")
    script = r"""Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
$owner = New-Object System.Windows.Forms.Form
$owner.ShowInTaskbar = $false
$owner.StartPosition = 'CenterScreen'
$owner.Size = New-Object System.Drawing.Size(1, 1)
$owner.Opacity = 0
$owner.TopMost = $true
if ($env:TYPEREEL_DIALOG_MODE -eq 'save') {
    $d = New-Object System.Windows.Forms.SaveFileDialog
    $d.OverwritePrompt = $true
    $d.AddExtension = $true
    $d.DefaultExt = 'typereel'
    $d.FileName = $env:TYPEREEL_DIALOG_NAME
} else { $d = New-Object System.Windows.Forms.OpenFileDialog }
$d.Title = $env:TYPEREEL_DIALOG_TITLE
$d.Filter = $env:TYPEREEL_DIALOG_FILTER
try {
    $owner.Show()
    $owner.Activate()
    if ($d.ShowDialog($owner) -eq [System.Windows.Forms.DialogResult]::OK) {
        [Console]::Out.Write($d.FileName)
    }
} finally {
    $d.Dispose()
    $owner.Dispose()
}
"""
    env = os.environ.copy()
    env.update(TYPEREEL_DIALOG_MODE="save" if save else "open",
               TYPEREEL_DIALOG_TITLE=title, TYPEREEL_DIALOG_FILTER=file_filter,
               TYPEREEL_DIALOG_NAME=suggested_name)
    result = subprocess.run(["powershell.exe", "-NoProfile", "-STA", "-Command", script],
                            capture_output=True, creationflags=FLAGS, env=env)
    if result.returncode:
        raise ValueError("Could not open the Windows file picker.")
    return result.stdout.decode("utf-8").strip() or None
