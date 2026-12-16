Renegade X 非官方简体中文汉化
适用版本：Release 1.2.1109（Patch 18038）
发布批次：2026-12-16 菜单与局内通报修正版

Windows 10 / 11 64 位
1. 从 GitHub Releases 下载 RenegadeX-Chinese-1.2.1109-Setup-x64.exe。
2. 退出游戏，双击安装包，选择包含 Binaries 和 UDKGame 的游戏根目录。
3. 安装后完全关闭并重新启动游戏，让设置界面读取中文配置。若快捷方式显式设置了语言，请改成 -language=chn。

离线安装包已包含所需工具。要还原，退出游戏后再次运行安装包，
选择「恢复安装前的文件」。安装会验证文件、保存备份，并按字段合并菜单和地图显示文本。

Linux / Steam Proton
1. 从 GitHub Releases 下载 ZIP 或使用 Git LFS 克隆 1.2.1109 分支。
2. 退出游戏，在解压目录运行 sh install_linux.sh "/你的游戏目录"。
3. 在原启动参数中保留 -language=chn。
4. 需要还原时，退出游戏后运行 sh install_linux.sh "/你的游戏目录" --restore。

脚本安装需要 Python 3.11 或更新版本；Windows 也可以运行 install_windows.bat。
可以在上一版汉化上直接升级，后续还原会使用首次安装前的备份。勿混装会替换同一批 U/UPK 文件的模组。
本批在 Linux/Proton 已验证正式客户端启动与山坡单人局载入。联机兼容性尚未复测。

中文字体来自 HarmonyOS Sans，完整许可见 HARMONYOS_SANS_LICENSE.txt。
原创脚本与翻译文本采用 CC BY-NC 4.0，完整条款见 LICENSE。
