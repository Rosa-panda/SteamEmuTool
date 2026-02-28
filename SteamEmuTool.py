import os
import shutil
import platform
import winreg
import re
import tempfile
import urllib.request
import webbrowser
import threading
import customtkinter as ctk
from tkinter import messagebox

# 设置外观模式为系统默认（通常为深色模式以增加极客感）
ctk.set_appearance_mode("System")  
ctk.set_default_color_theme("blue")  

class SteamEmuApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Steam 离线运行生成器 (Goldberg)")
        self.geometry("620x660")
        self.resizable(False, False)

        # 标题标签与更新按钮的框架
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=20, pady=(15, 5))

        self.title_label = ctk.CTkLabel(
            self.header_frame, text="Steam 离线运行文件部署工具", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.title_label.pack(side="left", pady=10)

        self.update_btn = ctk.CTkButton(
            self.header_frame, text="⬇️ 检查官方核心更新", width=120,
            command=self.check_update, fg_color="#1E90FF", hover_color="#0066CC"
        )
        self.update_btn.pack(side="right", pady=10)

        # 输入区域框架
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.pack(pady=10, padx=20, fill="x")

        # 第 1 行：游戏自动选择
        self.game_select_label = ctk.CTkLabel(self.input_frame, text="检测到的游戏:")
        self.game_select_label.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="w")
        
        self.games_dict = {} # 用于存储 { "游戏名 (AppID)": {"appid": "...", "path": "...", "modified": bool} }
        self.game_combobox = ctk.CTkComboBox(
            self.input_frame, width=350, 
            values=["未检测到游戏"], 
            command=self.on_game_selected
        )
        self.game_combobox.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        
        self.scan_btn = ctk.CTkButton(
            self.input_frame, text="重新扫描", width=80,
            command=self.scan_steam_games
        )
        self.scan_btn.grid(row=0, column=2, padx=(5, 10), pady=10)

        # 第 2 行：手动输入 AppID
        self.appid_label = ctk.CTkLabel(self.input_frame, text="手动指定 AppID:")
        self.appid_label.grid(row=1, column=0, padx=(10, 5), pady=(0, 10), sticky="w")

        self.appid_entry = ctk.CTkEntry(
            self.input_frame, placeholder_text="从上方选择或手动输入数字", width=350
        )
        self.appid_entry.grid(row=1, column=1, padx=5, pady=(0, 10), sticky="w")

        # 选项框架
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.pack(pady=10, padx=20, fill="x")

        self.disable_overlay_var = ctk.StringVar(value="on")
        self.checkbox_overlay = ctk.CTkCheckBox(
            self.options_frame, text="禁用 Steam Overlay 寻找提示 (避免报错或寻找Steam弹窗)",
            variable=self.disable_overlay_var, onvalue="on", offvalue="off"
        )
        self.checkbox_overlay.pack(padx=10, pady=10, anchor="w")

        self.auto_deploy_var = ctk.StringVar(value="on")
        self.checkbox_auto_deploy = ctk.CTkCheckBox(
            self.options_frame, text="🚀 开启自动部署：直接定位并替换游戏 dll (完全无痕，不在桌面生成垃圾)",
            variable=self.auto_deploy_var, onvalue="on", offvalue="off"
        )
        self.checkbox_auto_deploy.pack(padx=10, pady=(0, 10), anchor="w")

        # 操作按钮框架
        self.action_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_frame.pack(pady=(5, 10))

        self.generate_btn = ctk.CTkButton(
            self.action_frame, text="✅ 部署离线补丁", 
            font=ctk.CTkFont(weight="bold"), fg_color="#2FA572", hover_color="#107C41",
            command=self.generate_files, height=35
        )
        self.generate_btn.pack(side="left", padx=10)
        
        self.restore_btn = ctk.CTkButton(
            self.action_frame, text="♻️ 还原为官方正版", 
            font=ctk.CTkFont(weight="bold"), fg_color="#C42B1C", hover_color="#A42618",
            command=self.restore_game, height=35
        )
        self.restore_btn.pack(side="left", padx=10)

        # 日志输出框
        self.log_textbox = ctk.CTkTextbox(self, height=140, state="disabled")
        self.log_textbox.pack(padx=20, pady=(0, 20), fill="both", expand=True)
        
        # 初始化检查
        self.check_environment()
        # 启动时异步扫描
        self.after(100, self.scan_steam_games)
        
        # 清理之前可能产生的遗留项
        self.cleanup_legacy_folders()

    def log(self, message):
        """向日志框追加日志"""
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", message + "\n")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")
        self.update_idletasks()

    def check_environment(self):
        """检查必要的源文件是否存在"""
        dll_dir = "goldberg_dll"
        if not os.path.exists(dll_dir):
            self.log(f"[警告] 当前目录未找到 '{dll_dir}' 文件夹！部署可能会失败。")
        else:
            self.log(f"[就绪] 找到 '{dll_dir}' 基础补丁文件夹。")

    def cleanup_legacy_folders(self):
        """干掉老版本遗留在当前目录的所有 output_xxx 文件夹"""
        current_dir = os.getcwd()
        cleanedCount = 0
        for item in os.listdir(current_dir):
            if item.startswith("output_") and os.path.isdir(item):
                try:
                    shutil.rmtree(os.path.join(current_dir, item))
                    cleanedCount += 1
                except:
                    pass
        if cleanedCount > 0:
            self.log(f"[环境清理] 已主动打扫干净老版本残留在工具同目录的 {cleanedCount} 个碎片文件夹！")

    def on_game_selected(self, choice):
        """当选择了下拉框里的游戏时，自动填入 AppID"""
        if choice in self.games_dict:
            appid = self.games_dict[choice]["appid"]
            self.appid_entry.delete(0, "end")
            self.appid_entry.insert(0, appid)
            self.log(f"[选择] 已选中: {choice} -> AppID: {appid}")
        else:
            self.appid_entry.delete(0, "end")

    def is_game_modified(self, game_dir):
        """判断该游戏是否已经部署过离线补丁 (存在 .bak 备份文件)"""
        if not os.path.exists(game_dir): 
            return False
        for root, dirs, files in os.walk(game_dir):
            for file in files:
                if file.lower() in ("steam_api.dll.bak", "steam_api64.dll.bak"):
                    return True
        return False

    def scan_steam_games(self):
        """扫描本地已安装的 Steam 游戏"""
        self.log("正在自动搜索 Steam 已安装游戏并检测修改状态 (由于游戏较多可能需要几秒)...")
        self.game_combobox.set("扫描中...")
        self.update()
        
        steam_path = None
        # 读取注册表
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
            steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
            winreg.CloseKey(key)
        except Exception:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")
                steam_path, _ = winreg.QueryValueEx(key, "InstallPath")
                winreg.CloseKey(key)
            except Exception:
                pass
        
        if not steam_path or not os.path.exists(steam_path):
            self.log("[警告] 无法在注册表中发现 Steam 安装记录。")
            self._update_game_combobox([])
            return
            
        library_folders = [steam_path]
        vdf_path = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
        if os.path.exists(vdf_path):
            try:
                with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                    paths = re.findall(r'"path"\s+"([^"]+)"', content, re.IGNORECASE)
                    for p in paths:
                        clean_path = p.replace(r"\\\\", "\\").replace(r"\\", "\\")
                        clean_path = os.path.normpath(clean_path)
                        if clean_path not in library_folders and os.path.exists(clean_path):
                            library_folders.append(clean_path)
            except Exception as e:
                pass
                
        self.games_dict.clear()
        
        for lib in library_folders:
            apps_dir = os.path.join(lib, "steamapps")
            if not os.path.exists(apps_dir):
                continue
            for file in os.listdir(apps_dir):
                if file.startswith("appmanifest_") and file.endswith(".acf"):
                    acf_path = os.path.join(apps_dir, file)
                    try:
                        with open(acf_path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                            appid_match = re.search(r'"appid"\s+"(\d+)"', content, re.IGNORECASE)
                            name_match = re.search(r'"name"\s+"([^"]+)"', content, re.IGNORECASE)
                            installdir_match = re.search(r'"installdir"\s+"([^"]+)"', content, re.IGNORECASE)
                            
                            if appid_match and name_match and installdir_match:
                                appid = appid_match.group(1)
                                name = name_match.group(1)
                                installdir = installdir_match.group(1)
                                
                                # 排除常见的系统组件名称以避免干扰
                                if "Steamworks" in name or "Proton" in name or "SteamVR" in name or "Soundtrack" in name:
                                    continue
                                    
                                game_dir = os.path.join(apps_dir, "common", installdir)
                                is_modified = self.is_game_modified(game_dir)
                                
                                prefix = "[🔧已部署] " if is_modified else ""
                                display_name = f"{prefix}{name} ({appid})"
                                
                                self.games_dict[display_name] = {
                                    "appid": appid,
                                    "path": game_dir,
                                    "modified": is_modified
                                }
                    except Exception as e:
                        pass
        
        found_games = list(self.games_dict.keys())
        self._update_game_combobox(found_games)

    def _update_game_combobox(self, games_list):
        if games_list:
            games_list.sort(key=lambda x: (0 if "已部署" in x else 1, x.casefold()))
            games_list.insert(0, "--- 请选择您要处理的游戏 ---")
            self.game_combobox.configure(values=games_list)
            self.game_combobox.set(games_list[0])
            self.log(f"[成功] 扫描到 {len(games_list)-1} 个游戏！")
        else:
            self.game_combobox.configure(values=["未检测到任何游戏"])
            self.game_combobox.set("未检测到游戏")
            self.log("[警告] 未检测到游戏。")

    def deploy_to_game(self, output_dir, game_dir):
        """部署到游戏目录"""
        self.log(f"[部署] 正在往游戏内深水区植入文件...")
        found_target = False
        api_dll = "steam_api.dll"
        api64_dll = "steam_api64.dll"
        
        for root, dirs, files in os.walk(game_dir):
            for file in files:
                lower_file = file.lower()
                if lower_file in (api_dll, api64_dll):
                    found_target = True
                    target_path = os.path.join(root, file)
                    bak_path = target_path + ".bak"
                    
                    if not os.path.exists(bak_path):
                        try:
                            shutil.copy2(target_path, bak_path)
                            self.log(f"  [安全备份] {file} -> {file}.bak")
                        except Exception as e:
                            pass
                    
                    source_dll = os.path.join(output_dir, lower_file)
                    if os.path.exists(source_dll):
                        try:
                            shutil.copy2(source_dll, target_path)
                            self.log(f"  [完成覆盖] {os.path.relpath(target_path, game_dir)}")
                        except Exception as e:
                            self.log(f"  [覆盖失败] 面板报错可能文件被占用: {e}")
                            
                    steam_settings_src = os.path.join(output_dir, "steam_settings")
                    steam_settings_dst = os.path.join(root, "steam_settings")
                    try:
                        if os.path.exists(steam_settings_dst):
                            shutil.rmtree(steam_settings_dst)
                        shutil.copytree(steam_settings_src, steam_settings_dst)
                    except Exception as e:
                        pass

        if not found_target:
            self.log("  [未找到动态库] 游戏目录内没有检测到 steam_api.dll / steam_api64.dll，需注意该游戏是否采用第三方特殊保护。")
            return False
        else:
            self.log("  ✅ 无痕自动部署已完成！请直接启动验证。")
            return True
            
    def check_game_protection(self, appid, game_dir):
        """
        检查游戏是否存在无可争议的第三方加密强保护：
        1. 联网验证商店页面是否含有 Denuvo (D加密)
        """
        reasons = []

        self.log(f"[联网检测] 正在查询游戏 {appid} 的官方页面 DRM 特征...")
        self.update()
        try:
            import urllib.request
            url = f"https://store.steampowered.com/app/{appid}/"
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
                'Accept-Language': 'en-US,en;q=0.9',
                'Cookie': 'birthtime=283993201; lastagecheckage=1-0-1979; wants_mature_content=1'
            })
            html = urllib.request.urlopen(req, timeout=5).read().decode('utf-8')
            if "Denuvo" in html:
                reasons.append("查明该游戏使用 Denuvo (D加密) 技术。")
        except Exception:
            pass

        return reasons

    def generate_files(self):
        appid = self.appid_entry.get().strip()
        if not appid:
            messagebox.showerror("错误", "请先输入或选择游戏的 AppID！")
            return

        if not appid.isdigit():
            messagebox.showwarning("警告", "AppID 通常为纯数字，请检查。")
            
        current_game = self.game_combobox.get()
        game_dir = None
        if current_game in self.games_dict and self.games_dict[current_game]["appid"] == appid:
            game_dir = self.games_dict[current_game]["path"]

        # 执行安全检测，不支持的游戏直接拒绝部署
        reasons = self.check_game_protection(appid, game_dir)
        if reasons:
            msg = "\n".join(reasons)
            self.log("❌ [高危拦截] 部署已安全终止。该游戏被判定为无法直接破解：")
            self.log(f"   -> {msg}")
            messagebox.showerror(
                "不支持的受保护游戏", 
                f"安全拦截触发！\n\n{msg}\n\n此类游戏仅靠单纯的模拟器覆盖无法顺利处理，甚至会使其永久闪退。我们已取消本次执行以保全你的正版文件。"
            )
            return

        self.log("-" * 40)
        self.log(f"[执行] 开始组装，AppID: {appid}")

        dll_dir = "goldberg_dll"
        # 【重大更新】: 直接在操作系统的 Temp（内存临时缓存区）中创建，生成后完全不污染你的代码包和桌面！
        output_dir = tempfile.mkdtemp(prefix=f"SteamEmu_{appid}_")

        try:
            settings_dir = os.path.join(output_dir, "steam_settings", "settings")
            os.makedirs(settings_dir)

            api_dll = os.path.join(dll_dir, "steam_api.dll")
            api64_dll = os.path.join(dll_dir, "steam_api64.dll")

            if os.path.exists(api_dll): shutil.copy(api_dll, output_dir)
            if os.path.exists(api64_dll): shutil.copy(api64_dll, output_dir)

            appid_file = os.path.join(settings_dir, "steam_appid.txt")
            with open(appid_file, "w", encoding="utf-8") as f:
                f.write(appid)

            if self.disable_overlay_var.get() == "on":
                overlay_file = os.path.join(output_dir, "steam_settings", "disable_overlay.txt")
                with open(overlay_file, "w", encoding="utf-8") as f: pass

            if self.auto_deploy_var.get() == "on":
                current_choice = self.game_combobox.get()
                if current_choice in self.games_dict and self.games_dict[current_choice]["appid"] == appid:
                    game_dir = self.games_dict[current_choice]["path"]
                    if os.path.exists(game_dir):
                        self.deploy_to_game(output_dir, game_dir)
                        self.scan_steam_games() # 刷新状态
                    else:
                        self.log(f"[错误] 目录未找到: {game_dir}")
                else:
                    self.log("[提示] 切换手动部署模式：自动为您弹出临时密匣。用完它会自动被系统挥发清除。")
                    if platform.system() == "Windows": os.startfile(output_dir)
            else:
                self.log("[提示] 已放置于隐秘缓存。正在打开...")
                if platform.system() == "Windows": os.startfile(output_dir)
                
            # 清理：如果启用了自动部署，用完立刻删除 Temp（若没启用则留给用户手动复制，系统重启也会自动回收）
            if self.auto_deploy_var.get() == "on":
                if os.path.exists(output_dir):
                    shutil.rmtree(output_dir)

        except Exception as e:
            self.log(f"[异常] 发生错误: {str(e)}")

    def restore_game(self):
        current_choice = self.game_combobox.get()
        if current_choice not in self.games_dict:
            messagebox.showwarning("警告", "请下拉选择一个你要治疗的 [🔧已部署] 标志游戏！")
            return
            
        game_dir = self.games_dict[current_choice]["path"]
        appid = self.games_dict[current_choice]["appid"]
        
        if not os.path.exists(game_dir): return
            
        self.log("-" * 40)
        self.log(f"[还原] 正在将深海里的 {current_choice} 净化还原为官方正版...")
        
        restored_any = False
        api_dll = "steam_api.dll"
        api64_dll = "steam_api64.dll"
        
        try:
            for root, dirs, files in os.walk(game_dir):
                for file in files:
                    lower_file = file.lower()
                    if lower_file in (api_dll + ".bak", api64_dll + ".bak"):
                        original_dll_name = file[:-4]
                        target_path = os.path.join(root, original_dll_name)
                        bak_path = os.path.join(root, file)
                        
                        if os.path.exists(target_path): os.remove(target_path)
                        shutil.move(bak_path, target_path)
                        self.log(f"  [恢复] 重置 DLL: {original_dll_name}")
                        restored_any = True
                        
                        steam_settings_dir = os.path.join(root, "steam_settings")
                        if os.path.exists(steam_settings_dir):
                            shutil.rmtree(steam_settings_dir)
                            self.log(f"  [抽离] 连带摘除其暗藏的配置文件")
                            
            if restored_any:
                self.log("  ♻️ 从头到脚一尘不染：净化完成！")
                self.scan_steam_games() 
            else:
                self.log("  [中止] 没有检测到篡改记录 (.bak 不存在)。")
                
        except Exception as e:
            self.log(f"  [执行中断] 阻断原因: {e}")

    # ============================
    # 核心更新业务处理区
    # ============================
    def check_update(self):
        self.log("-" * 40)
        self.log("[网络] 正在实时侦测并拉取官方 Goldberg 底层核心 DLL，请稍后...")
        self.update_btn.configure(state="disabled", text="拉取中...")
        threading.Thread(target=self._update_task_async, daemon=True).start()

    def _update_task_async(self):
        try:
            import ssl
            context = ssl._create_unverified_context()
            
            # 直接提取 GitLab 服务器上最新那次构建结果里的原生 dll 文件链接
            url_32 = "https://gitlab.com/Mr_Goldberg/goldberg_emulator/-/jobs/4247811310/artifacts/raw/steam_api.dll"
            url_64 = "https://gitlab.com/Mr_Goldberg/goldberg_emulator/-/jobs/4247811310/artifacts/raw/steam_api64.dll"
            
            dll_dir = os.path.join(os.getcwd(), 'goldberg_dll')
            if not os.path.exists(dll_dir):
                os.makedirs(dll_dir)
                
            save_path_32 = os.path.join(dll_dir, "steam_api.dll")
            save_path_64 = os.path.join(dll_dir, "steam_api64.dll")
            
            self.log(f"[指令] 执行强对流通道，只单独提取两个原生动态运行库...")
            # 下载 32 位 DLL
            req_32 = urllib.request.Request(url_32, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req_32, timeout=60, context=context) as response, open(save_path_32, 'wb') as out_file:
                shutil.copyfileobj(response, out_file)
                
            # 下载 64 位 DLL
            req_64 = urllib.request.Request(url_64, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req_64, timeout=60, context=context) as response, open(save_path_64, 'wb') as out_file:
                shutil.copyfileobj(response, out_file)
                
            self.log(f"✅ [成功] 极简替换完成！只下载了那 2 个 dll 并已为您写入 goldberg_dll 文件夹。")
            self.log(f"-> 没有任何垃圾文件、没有任何多余弹出窗口，享受你的离线研究吧。")
            
        except Exception as e:
            self.log(f"[网络阻断] 侦测到环境握手异常，连直连通道都受阻 ({str(e)})")
            self.log("-> 把加速器打开或者手动去搜寻对应版本吧！")
        finally:
            self.after(0, lambda: self.update_btn.configure(state="normal", text="⬇️ 检查官方核心更新"))

if __name__ == "__main__":
    app = SteamEmuApp()
    app.mainloop()
