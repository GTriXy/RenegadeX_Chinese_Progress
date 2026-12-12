# 构建离线 Windows 安装器

先用 Git LFS 获取 `payload/` 的实际文件。使用官方 CPython 3.13.11 Windows AMD64 嵌入包和 Inno Setup 6.7.3 的简体中文语言文件。

```bash
python3 windows/stage.py /tmp/rx-setup python-3.13.11-embed-amd64.zip ChineseSimplified.isl
```

在 Windows（或 Wine）运行 Inno Setup 的 `ISCC.exe`，传入生成目录中的 `installer.iss`。输出位于生成目录的 `output/`。安装与还原共用仓库根目录的 `install.py`。
