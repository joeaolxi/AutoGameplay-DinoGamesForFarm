Option Explicit

Dim shell, files, args, folder, logPath, seconds, attempts, node, python, command
Set shell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
Set args = WScript.Arguments

If args.Count < 1 Or args.Count > 5 Then
    WScript.Echo "Usage: start_dino.vbs new-log-path [seconds] [attempts] [node.exe] [python.exe]"
    WScript.Quit 2
End If

folder = files.GetParentFolderName(WScript.ScriptFullName)
logPath = files.GetAbsolutePathName(args(0))
seconds = 1320
attempts = 12
node = "node.exe"
python = "python"
If args.Count > 1 Then seconds = args(1)
If args.Count > 2 Then attempts = args(2)
If args.Count > 3 Then node = args(3)
If args.Count > 4 Then python = args(4)

If Not IsNumeric(seconds) Or Not IsNumeric(attempts) Then
    WScript.Echo "Seconds and attempts must be positive integers."
    WScript.Quit 2
End If
If CDbl(seconds) <= 0 Or CDbl(attempts) <= 0 Or CDbl(seconds) <> Fix(CDbl(seconds)) Or CDbl(attempts) <> Fix(CDbl(attempts)) Then
    WScript.Echo "Seconds and attempts must be positive integers."
    WScript.Quit 2
End If
If files.FileExists(logPath) Or Not files.FolderExists(files.GetParentFolderName(logPath)) Then
    WScript.Echo "Choose a new log file inside an existing writable folder."
    WScript.Quit 2
End If

shell.Environment("Process")("DINO_PYTHON") = python
command = Quoted(node) & " " & Quoted(folder & "\run_dino.mjs") & " " & _
    CStr(CDbl(seconds)) & " " & CStr(CDbl(attempts)) & " " & Quoted(logPath)
shell.Run command, 0, False

Function Quoted(value)
    Quoted = Chr(34) & value & Chr(34)
End Function
