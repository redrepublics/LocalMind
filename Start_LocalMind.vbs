
Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

AppDir = FSO.GetParentFolderName(WScript.ScriptFullName)
LogDir = AppDir & "\LOGS"

If Not FSO.FolderExists(LogDir) Then
    FSO.CreateFolder(LogDir)
End If

LogFile = LogDir & "\startup.log"

Command = """" & AppDir & "\LocalMind.exe"" 1>>""" & LogFile & """ 2>>&1"

WshShell.CurrentDirectory = AppDir
WshShell.Run "cmd.exe /c " & Command, 0, True
