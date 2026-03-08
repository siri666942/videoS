# 从服务器拉取项目（排除无用文件）+ SSH 免密登录

## 一、拉取项目且不传无用内容

`scp` 本身**不支持**排除目录，所以用下面两种方式之一。

### 方式 A：用 rsync（推荐，需 Git Bash 或 WSL）

在 **Git Bash** 或 **WSL** 里执行（排除 node_modules、venv、.git、data、.env 等）：

```bash
rsync -avz --progress \
  --exclude 'node_modules' \
  --exclude 'frontend/node_modules' \
  --exclude 'frontend/dist' \
  --exclude 'venv' \
  --exclude '.git' \
  --exclude 'data' \
  --exclude '.env' \
  --exclude '.env.*' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude '*.log' \
  --exclude 'logs' \
  --exclude '.vscode' \
  --exclude '.idea' \
  --exclude '*.mp4' \
  --exclude '.DS_Store' \
  ubuntu@118.195.155.25:~/projects/videoS/ /c/Users/lenovo/Desktop/videoS/
```

说明：目标路径在 Git Bash 里写成 `/c/Users/lenovo/Desktop/videoS/`（注意末尾斜杠表示同步到该目录下）。

### 方式 B：服务器打 tar 包，再在本地收成 .tar 并解压（无 rsync 时用）

**Git Bash 专用（一条命令导出成 .tar）**：在你自己电脑的 Git Bash 里执行，整段复制一行贴进去即可。

```bash
ssh ubuntu@118.195.155.25 "cd ~/projects/videoS && tar cf - --exclude=node_modules --exclude=frontend/node_modules --exclude=frontend/dist --exclude=venv --exclude=.git --exclude=data --exclude=.env --exclude=__pycache__ --exclude='*.pyc' --exclude='*.log' --exclude=logs --exclude=.vscode --exclude=.idea --exclude='*.mp4' ." > /c/Users/lenovo/Desktop/videoS.tar
```

- 会提示输入一次服务器密码（免密配好后就不用）。
- 完成后桌面上有 `videoS.tar`，就是整份项目（已排除 node_modules、venv、.git、data 等）。

**步骤 2：解压到文件夹**（仍在 Git Bash）：

```bash
mkdir -p /c/Users/lenovo/Desktop/videoS
tar -xf /c/Users/lenovo/Desktop/videoS.tar -C /c/Users/lenovo/Desktop/videoS
```

解压后桌面上的 `videoS` 文件夹里就是完整项目代码。

---

## 二、配置公钥私钥免密码登录

在 **你自己电脑（Windows）** 上做下面几步。

### 1. 生成一对公钥/私钥（没有的话）

PowerShell 或 CMD：

```powershell
ssh-keygen -t ed25519 -f %USERPROFILE%\.ssh\id_ed25519 -N ""
```

- `-N ""` 表示空密码，以后本机用这把密钥时不用再输密码。  
- 若提示 “Overwrite (y/n)?” 且你已有密钥，选 `n` 不覆盖。

Git Bash：

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N ""
```

### 2. 把公钥传到服务器（免密就靠这一步）

**方法 2a：用 ssh-copy-id（Git Bash / WSL 一般自带）**

```bash
ssh-copy-id ubuntu@118.195.155.25
```

按提示输入一次服务器密码，之后即可免密。

**方法 2b：Windows 没有 ssh-copy-id 时，用一条命令把公钥追加到服务器**

PowerShell：

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh ubuntu@118.195.155.25 "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

CMD：

```cmd
type %USERPROFILE%\.ssh\id_ed25519.pub | ssh ubuntu@118.195.155.25 "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

执行时会要求输入一次服务器密码，输入后公钥就写进服务器的 `~/.ssh/authorized_keys` 了。

### 3. 验证免密是否生效

```bash
ssh ubuntu@118.195.155.25
```

不再提示输入密码、直接进服务器即表示免密登录和 scp/rsync 免密都已生效。

---

## 三、一键操作区（免密配置好后）

- **rsync 拉取（Git Bash）**：见上面「方式 A」整段复制执行。  
- **免密配置**：按「二」中 1 → 2 → 3 顺序执行即可。
