import subprocess
import sys
import os
import json
import platform
import time
import shutil

# ==============================================================================
# KONFIGURASI GLOBAL
# ==============================================================================
NANO_FLAGS = [
    "prompt-api-for-gemini-nano@2", 
    "optimization-guide-on-device-model@2", 
    "summarization-api-for-gemini-nano@1",
    "writer-api-for-gemini-nano@1",
    "rewriter-api-for-gemini-nano@1"
]

GEMMA_FLAGS = [
    "prompt-api-for-gemini-nano@2", 
    "optimization-guide-on-device-model@2", 
    "gemma4-for-built-in-ai@1",
    "on-device-model-speculative-decoding@1" 
]

ALL_AI_FLAGS_TO_CLEAN = ["prompt-api", "optimization-guide", "gemma4-for", "on-device-model", "summarization-api", "writer-api", "rewriter-api"]

def get_base_dirs():
    system = platform.system()
    if system == "Darwin":
        return [
            os.path.expanduser("~/Library/Application Support/Google/Chrome"),
            os.path.expanduser("~/Library/Application Support/Google/Chrome Dev"),
            os.path.expanduser("~/Library/Application Support/Google/Chrome Canary")
        ]
    elif system == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
        return [
            os.path.join(local_app_data, "Google\\Chrome\\User Data"),
            os.path.join(local_app_data, "Google\\Chrome Dev\\User Data"),
            os.path.join(local_app_data, "Google\\Chrome SxS\\User Data")
        ]
    else:
        return [
            os.path.expanduser("~/.config/google-chrome"),
            os.path.expanduser("~/.config/google-chrome-unstable"),
            os.path.expanduser("~/.config/google-chrome-canary")
        ]

def get_chrome_config():
    system = platform.system()
    if system == "Darwin":
        return {
            "stable": {"exe": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "state": os.path.expanduser("~/Library/Application Support/Google/Chrome/Local State")},
            "dev": {"exe": "/Applications/Google Chrome Dev.app/Contents/MacOS/Google Chrome Dev", "state": os.path.expanduser("~/Library/Application Support/Google/Chrome Dev/Local State")},
            "canary": {"exe": "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary", "state": os.path.expanduser("~/Library/Application Support/Google/Chrome Canary/Local State")}
        }
    elif system == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
        prog_files = os.environ.get("PROGRAMFILES", "C:\\Program Files")
        prog_files_x86 = os.environ.get("PROGRAMFILES(X86)", "C:\\Program Files (x86)")
        def find_exe(paths):
            for p in paths:
                if os.path.exists(p): return p
            return paths[0]
        return {
            "stable": {"exe": find_exe([os.path.join(prog_files, "Google\\Chrome\\Application\\chrome.exe"), os.path.join(prog_files_x86, "Google\\Chrome\\Application\\chrome.exe")]), "state": os.path.join(local_app_data, "Google\\Chrome\\User Data\\Local State")},
            "dev": {"exe": find_exe([os.path.join(prog_files, "Google\\Chrome Dev\\Application\\chrome.exe"), os.path.join(prog_files_x86, "Google\\Chrome Dev\\Application\\chrome.exe")]), "state": os.path.join(local_app_data, "Google\\Chrome Dev\\User Data\\Local State")},
            "canary": {"exe": os.path.join(local_app_data, "Google\\Chrome SxS\\Application\\chrome.exe"), "state": os.path.join(local_app_data, "Google\\Chrome SxS\\User Data\\Local State")}
        }
    else:
        return {
            "stable": {"exe": "/opt/google/chrome/chrome", "state": os.path.expanduser("~/.config/google-chrome/Local State")},
            "dev": {"exe": "/opt/google/chrome-unstable/chrome", "state": os.path.expanduser("~/.config/google-chrome-unstable/Local State")},
            "canary": {"exe": "/opt/google/chrome-canary/chrome", "state": os.path.expanduser("~/.config/google-chrome-canary/Local State")}
        }

# ==============================================================================
# FUNGSI UTILITAS
# ==============================================================================
def check_ram():
    system = platform.system()
    try:
        if system == "Windows":
            out = subprocess.check_output('wmic computersystem get TotalPhysicalMemory', shell=True).decode()
            return int([x for x in out.split() if x.isdigit()][0]) / (1024**3)
        elif system == "Darwin":
            return int(subprocess.check_output(['sysctl', '-n', 'hw.memsize']).decode()) / (1024**3)
        else:
            with open('/proc/meminfo') as f:
                for line in f:
                    if 'MemTotal' in line: return int(line.split()[1]) / (1024**2)
    except:
        pass
    return 8.0

def kill_chrome():
    print("[INFO] Menutup proses Google Chrome di background...")
    sys = platform.system()
    try:
        if sys == "Windows":
            subprocess.run(['taskkill', '/F', '/IM', 'chrome.exe', '/T'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(['pkill', '-f', 'Google Chrome'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
    except: pass

def backup_local_state(path):
    if os.path.exists(path):
        backup_path = path + ".bak"
        try:
            shutil.copyfile(path, backup_path)
            print(f"[INFO] Backup konfigurasi dibuat: {backup_path}")
        except Exception as e:
            print(f"[WARNING] Gagal membuat backup: {e}")

def restore_local_state(path):
    backup_path = path + ".bak"
    if os.path.exists(backup_path):
        try:
            shutil.copyfile(backup_path, path)
            print("[SUCCESS] Rollback berhasil! Pengaturan awal Anda dikembalikan.")
        except Exception as e:
            print(f"[ERROR] Gagal melakukan rollback: {e}")

# ==============================================================================
# FUNGSI UTAMA
# ==============================================================================
def enable_ai(version_key, ai_mode):
    config = get_chrome_config()[version_key]
    state_path = config["state"]
    
    if not os.path.exists(state_path):
        print(f"[ERROR] File konfigurasi Chrome {version_key.capitalize()} tidak ditemukan. Buka browser minimal 1x.")
        return False
        
    backup_local_state(state_path)
    
    try:
        with open(state_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        if "browser" not in data: data["browser"] = {}
        if "enabled_labs_experiments" not in data["browser"]: data["browser"]["enabled_labs_experiments"] = []
            
        experiments = data["browser"]["enabled_labs_experiments"]
        cleaned_experiments = [e for e in experiments if not any(f in e for f in ALL_AI_FLAGS_TO_CLEAN)]
        
        flags_to_apply = GEMMA_FLAGS if ai_mode == "gemma4" else NANO_FLAGS
        for flag in flags_to_apply:
            if flag not in cleaned_experiments:
                cleaned_experiments.append(flag)
                
        data["browser"]["enabled_labs_experiments"] = cleaned_experiments
        with open(state_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, separators=(',', ':'))
            
        print(f"[SUCCESS] Konfigurasi {ai_mode.upper()} berhasil disuntikkan ke chrome://flags!")
        return True
    except Exception as e:
        print(f"[ERROR] Gagal memodifikasi Local State: {e}")
        restore_local_state(state_path)
        return False

def launch_chrome_with_flags(version_key, ai_mode):
    config = get_chrome_config()[version_key]
    exe = config["exe"]
    
    if not os.path.exists(exe):
        print(f"[ERROR] Chrome executable tidak ditemukan di {exe}")
        return
        
    features = "PromptAPIForGeminiNano,OptimizationGuideOnDeviceModel"
    if ai_mode == "gemma4": features += ",Gemma4ForBuiltInAi,OnDeviceModelSpeculativeDecoding"
    else: features += ",SummarizationAPIForGeminiNano"
        
    cmd = [exe, f"--enable-features={features}", "--optimization-guide-on-device-model-bypass-perf-requirement"]
    print(f"[INFO] Meluncurkan Chrome {version_key.capitalize()}...")
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def reset_and_clean_cache():
    print("\n[INFO] Memulai proses pembersihan Cache Model & Flags...")
    kill_chrome()
    base_dirs = get_base_dirs()
    for b_dir in base_dirs:
        if os.path.exists(b_dir):
            state_path = os.path.join(b_dir, "Local State")
            backup_local_state(state_path)
            try:
                if os.path.exists(state_path):
                    with open(state_path, 'r', encoding='utf-8') as f: data = json.load(f)
                    if "browser" in data and "enabled_labs_experiments" in data["browser"]:
                        data["browser"]["enabled_labs_experiments"] = [
                            f for f in data["browser"]["enabled_labs_experiments"] if not any(x in f for x in ALL_AI_FLAGS_TO_CLEAN)
                        ]
                        with open(state_path, 'w', encoding='utf-8') as f: json.dump(data, f, separators=(',', ':'))
            except: pass
            
            for folder in ["OptimizationGuideOnDeviceModel", "OptimizationGuideModelsManifest", "OptGuideManifestModel", "OptGuideOnDeviceModel"]:
                folder_path = os.path.join(b_dir, folder)
                if os.path.exists(folder_path):
                    try: shutil.rmtree(folder_path); print(f"  [DELETED] {folder}")
                    except: print(f"  [FAILED] Gagal hapus {folder}")
    print("[SUCCESS] Seluruh model AI dan pengaturan telah di-reset.")

def main():
    while True:
        print("\n======================================================")
        print("      CHROME AI MANAGER: MASTER HUB (One-Click)       ")
        print("      Dikembangkan oleh: Subuh Kurniawan              ")
        print("======================================================")
        print("1. Aktifkan Mode Gemini Nano (Standar / Hemat RAM)")
        print("2. Aktifkan Mode Gemma 4 (Ekstensif / Spek Tinggi)")
        print("3. Bersihkan Cache Model & Reset Pengaturan AI")
        print("4. Keluar")
        
        choice = input("\nPilih Menu (1-4): ").strip()
        
        if choice == '4':
            print("Sampai jumpa!")
            sys.exit(0)
            
        elif choice in ['1', '2']:
            ai_mode = "nano" if choice == '1' else "gemma4"
            ram_gb = check_ram()
            if ram_gb < 8.0:
                print(f"[WARNING] RAM Anda ({ram_gb:.1f} GB) di bawah standar minimum Google (8GB).")
                if input("Tetap lanjutkan? (Y/N): ").strip().lower() != 'y': continue
                
            print("\nBrowser Target:")
            print("1. Stable (Biasa)")
            print("2. Dev")
            print("3. Canary")
            print("4. Semua")
            b_choice = input("Pilih (1/2/3/4): ").strip()
            
            kill_chrome()
            
            versions = ["stable"] if b_choice == '1' else ["dev"] if b_choice == '2' else ["canary"] if b_choice == '3' else ["stable", "dev", "canary"]
            for v in versions:
                if enable_ai(v, ai_mode):
                    if b_choice != '4': launch_chrome_with_flags(v, ai_mode)
                    
        elif choice == '3':
            confirm = input("[WARNING] Ini akan menghapus bergiga-giga data cache model. Lanjut? (Y/N): ")
            if confirm.strip().lower() == 'y':
                reset_and_clean_cache()

if __name__ == "__main__":
    main()
