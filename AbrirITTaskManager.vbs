' Abre o IT Task Manager sem mostrar janela preta do CMD
Set oShell = CreateObject("WScript.Shell")
strPath = Left(WScript.ScriptFullName, InStrRev(WScript.ScriptFullName, "\"))
oShell.Run "python """ & strPath & "it_task_manager.py""", 0, False
