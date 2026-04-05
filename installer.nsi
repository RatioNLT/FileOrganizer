;--------------------------------
; 智能文件整理助手 NSIS安装脚本
;--------------------------------

; 基本信息
!define PRODUCT_NAME "智能文件整理助手"
!define PRODUCT_VERSION "2.0"
!define PRODUCT_PUBLISHER "FileOrganizer"
!define PRODUCT_WEB_SITE "https://github.com/fileorganizer"
!define PRODUCT_DIR_REGKEY "Software\Microsoft\Windows\CurrentVersion\App Paths\FileOrganizer.exe"
!define PRODUCT_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${PRODUCT_NAME}"
!define PRODUCT_UNINST_ROOT_KEY "HKLM"

; 压缩设置
SetCompressor /SOLID lzma
SetCompressorDictSize 64

; 现代界面
!include "MUI2.nsh"
!include "FileFunc.nsh"

;--------------------------------
; MUI 设置
!define MUI_ABORTWARNING
!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "welcome.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_BITMAP "header.bmp"

; 欢迎页面
!insertmacro MUI_PAGE_WELCOME

; 许可证页面
!insertmacro MUI_PAGE_LICENSE "LICENSE.txt"

; 安装目录选择
!define MUI_PAGE_CUSTOMFUNCTION_PRE "CheckInstallPath"
!insertmacro MUI_PAGE_DIRECTORY

; 开始菜单选择
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE "CheckStartMenuFolder"
!insertmacro MUI_PAGE_STARTMENU Application $PRODUCT_NAME

; 安装过程页面
!insertmacro MUI_PAGE_INSTFILES

; 完成页面
!define MUI_FINISHPAGE_RUN "$INSTDIR\FileOrganizer.exe"
!define MUI_FINISHPAGE_RUN_TEXT "立即启动智能文件整理助手"
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\README.txt"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "查看使用说明"
!insertmacro MUI_PAGE_FINISH

; 卸载页面
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; 语言
!insertmacro MUI_LANGUAGE "SimpChinese"

;--------------------------------
; 安装程序属性
Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "FileOrganizer_Setup.exe"
InstallDir "$PROGRAMFILES\FileOrganizer"
InstallDirRegKey HKLM "${PRODUCT_DIR_REGKEY}" ""
ShowInstDetails show
ShowUnInstDetails show
RequestExecutionLevel admin

;--------------------------------
; 安装前检查
Function CheckInstallPath
  StrCpy $INSTDIR "$PROGRAMFILES\FileOrganizer"
FunctionEnd

Function CheckStartMenuFolder
  ; 检查开始菜单文件夹
FunctionEnd

;--------------------------------
; 安装部分
Section "主程序" SEC01
  SetOutPath "$INSTDIR"
  
  ; 停止可能正在运行的程序
  ExecWait 'taskkill /f /im FileOrganizer.exe'
  Sleep 1000
  
  ; 安装主程序
  File "dist\FileOrganizer.exe"
  File "icon.ico"
  File "README.md"
  File "LICENSE.txt"
  
  ; 创建配置文件（如果不存在）
  IfFileExists "$INSTDIR\config.json" 0 +2
    CopyFiles "$INSTDIR\config.json" "$INSTDIR\config_backup.json"
  File "config.json"
  
  ; 创建示例文件
  File "example.yaml"
  
  ; 创建日志目录
  CreateDirectory "$INSTDIR\logs"
  CreateDirectory "$INSTDIR\cache"
  
  ; 创建开始菜单快捷方式
  !insertmacro MUI_STARTMENU_WRITE_BEGIN Application
  CreateDirectory "$SMPROGRAMS\$PRODUCT_NAME"
  CreateShortCut "$SMPROGRAMS\$PRODUCT_NAME\${PRODUCT_NAME}.lnk" "$INSTDIR\FileOrganizer.exe"
  CreateShortCut "$SMPROGRAMS\$PRODUCT_NAME\卸载.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortCut "$SMPROGRAMS\$PRODUCT_NAME\配置文件夹.lnk" "$INSTDIR"
  !insertmacro MUI_STARTMENU_WRITE_END
  
  ; 创建桌面快捷方式
  CreateShortCut "$DESKTOP\${PRODUCT_NAME}.lnk" "$INSTDIR\FileOrganizer.exe"
  
  ; 创建开机启动项（可选）
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "FileOrganizer" '"$INSTDIR\FileOrganizer.exe" /minimized'
  
  ; 写入卸载信息
  WriteRegStr HKLM "${PRODUCT_DIR_REGKEY}" "" "$INSTDIR\FileOrganizer.exe"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "DisplayName" "$(^Name)"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "UninstallString" "$INSTDIR\Uninstall.exe"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "DisplayIcon" "$INSTDIR\FileOrganizer.exe"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "Publisher" "${PRODUCT_PUBLISHER}"
  WriteRegStr ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "URLInfoAbout" "${PRODUCT_WEB_SITE}"
  WriteRegDWORD ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "NoModify" 1
  WriteRegDWORD ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "NoRepair" 1
  
  ; 计算安装大小
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}" "EstimatedSize" "$0"
  
  ; 注册文件关联（可选）
  WriteRegStr HKCR ".cses" "" "CSESFile"
  WriteRegStr HKCR "CSESFile\DefaultIcon" "" "$INSTDIR\FileOrganizer.exe,0"
  WriteRegStr HKCR "CSESFile\shell\open\command" "" '"$INSTDIR\FileOrganizer.exe" "%1"'
  
SectionEnd

; 创建卸载程序
Section -Post
  WriteUninstaller "$INSTDIR\Uninstall.exe"
SectionEnd

;--------------------------------
; 卸载部分
Section Uninstall
  ; 停止程序
  ExecWait 'taskkill /f /im FileOrganizer.exe'
  Sleep 1000
  
  ; 删除文件
  Delete "$INSTDIR\FileOrganizer.exe"
  Delete "$INSTDIR\Uninstall.exe"
  Delete "$INSTDIR\icon.ico"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\LICENSE.txt"
  Delete "$INSTDIR\example.yaml"
  
  ; 删除快捷方式
  !insertmacro MUI_STARTMENU_GETFOLDER Application $ICONS_GROUP
  Delete "$SMPROGRAMS\$ICONS_GROUP\${PRODUCT_NAME}.lnk"
  Delete "$SMPROGRAMS\$ICONS_GROUP\卸载.lnk"
  Delete "$SMPROGRAMS\$ICONS_GROUP\配置文件夹.lnk"
  RMDir "$SMPROGRAMS\$ICONS_GROUP"
  Delete "$DESKTOP\${PRODUCT_NAME}.lnk"
  
  ; 删除注册表项
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Run\FileOrganizer"
  DeleteRegKey HKLM "${PRODUCT_DIR_REGKEY}"
  DeleteRegKey ${PRODUCT_UNINST_ROOT_KEY} "${PRODUCT_UNINST_KEY}"
  DeleteRegKey HKCR ".cses"
  DeleteRegKey HKCR "CSESFile"
  
  ; 删除配置文件（可选，询问用户）
  MessageBox MB_YESNO "是否删除配置文件？" IDNO NoDeleteConfig
    Delete "$INSTDIR\config.json"
    Delete "$INSTDIR\config_backup.json"
    RMDir /r "$INSTDIR\logs"
    RMDir /r "$INSTDIR\cache"
  NoDeleteConfig:
  
  ; 删除安装目录
  RMDir "$INSTDIR"
  
  MessageBox MB_ICONINFORMATION|MB_OK "${PRODUCT_NAME} 已成功卸载。"
SectionEnd

;--------------------------------
; 安装后消息
Function .onInstSuccess
  MessageBox MB_ICONINFORMATION|MB_OK "${PRODUCT_NAME} 安装成功！$\n$\n程序将开机自动启动，你也可以在开始菜单中找到它。"
FunctionEnd

; 卸载前消息
Function un.onInit
  MessageBox MB_ICONQUESTION|MB_YESNO|MB_DEFBUTTON2 "确定要卸载 ${PRODUCT_NAME} 吗？" IDYES +2
  Abort
FunctionEnd