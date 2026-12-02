import os
import sys
import re
import json
import hashlib
import shutil
import subprocess
import threading
import urllib.parse
import ctypes
from ctypes import wintypes
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from PIL import Image
import webview

class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("wFunc", wintypes.UINT),
        ("pFrom", wintypes.LPCWSTR),
        ("pTo", wintypes.LPCWSTR),
        ("fFlags", ctypes.c_uint16),
        ("fAnyOperationsAborted", wintypes.BOOL),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", wintypes.LPCWSTR),
    ]

def move_to_recycle_bin(filepath):
    """安全将文件移至 Windows 系统回收站"""
    FO_DELETE = 3
    FOF_ALLOWUNDO = 0x0040
    FOF_NOCONFIRMATION = 0x0010
    FOF_SILENT = 0x0004
    abs_path = os.path.abspath(filepath)
    buf = ctypes.create_unicode_buffer(abs_path + '\0')
    op = SHFILEOPSTRUCTW()
    op.hwnd = None
    op.wFunc = FO_DELETE
    op.pFrom = ctypes.cast(buf, wintypes.LPCWSTR)
    op.pTo = None
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT
    op.fAnyOperationsAborted = False
    op.hNameMappings = None
    op.lpszProgressTitle = None
    res = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if res != 0:
        raise OSError(f"移至回收站失败 (错误码 {res})")

# 解除大图像素上限限制，允许处理超高分辨率地图 (如 10000x10000 全景图)
Image.MAX_IMAGE_PIXELS = None

if getattr(sys, 'frozen', False):
    EXE_DIR = os.path.dirname(sys.executable)
    BUNDLE_DIR = getattr(sys, '_MEIPASS', EXE_DIR)
else:
    EXE_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = EXE_DIR

DATA_DIR = os.path.join(EXE_DIR, 'data')
THUMB_DIR = os.path.join(DATA_DIR, 'thumbnails')
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(THUMB_DIR, exist_ok=True)

DB_PATH = os.path.join(DATA_DIR, 'mapdeck_store.json')
DIST_DIR = os.path.join(BUNDLE_DIR, 'frontend_dist')

# 基础数据模板
store_data = {
    "sources": [],
    "categories": [],
    "tags": [
        {"id": "tag_1", "name": "紧急备战", "color": "#d4af37"},
        {"id": "tag_2", "name": "酒馆", "color": "#e5c07b"},
        {"id": "tag_3", "name": "地牢", "color": "#a074c4"},
        {"id": "tag_4", "name": "Boss战", "color": "#e06c75"},
        {"id": "tag_5", "name": "水下", "color": "#56b6c2"},
        {"id": "tag_6", "name": "森林", "color": "#98c379"},
        {"id": "tag_7", "name": "城市街道", "color": "#61afef"},
        {"id": "tag_8", "name": "废墟遗迹", "color": "#c678dd"}
    ],
    "favorites": [],
    "stash": [],
    "maps": {},
    "settings": {
        "theme": "parchment-light",
        "cardSize": 240,
        "tagLogic": "AND",
        "multiGridTag": False,
        "multiTimeTag": False,
        "multiWeatherTag": False
    }
}

if os.path.exists(DB_PATH):
    try:
        with open(DB_PATH, 'r', encoding='utf-8') as f:
            loaded = json.load(f)
            for k, v in loaded.items():
                if k == 'settings' and isinstance(v, dict):
                    store_data['settings'].update(v)
                else:
                    store_data[k] = v
    except Exception as e:
        print("Load db error:", e)
else:
    with open(DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(store_data, f, ensure_ascii=False, indent=2)

# 清理数据库中残存的 macOS 隐藏文件 (如 ._* 或 __MACOSX 目录)
def cleanup_mac_junk_entries():
    removed_count = 0
    for mid in list(store_data["maps"].keys()):
        item = store_data["maps"][mid]
        dname = item.get("diskName", "")
        fpath = item.get("fullPath", "")
        size = item.get("size", 0)
        if dname.startswith('._') or dname.startswith('.') or '__MACOSX' in fpath or size < 1024:
            del store_data["maps"][mid]
            removed_count += 1
    if removed_count > 0:
        print(f"Cleaned {removed_count} macOS AppleDouble/corrupt junk entries from database.")
        try:
            with open(DB_PATH, 'w', encoding='utf-8') as f:
                json.dump(store_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Save db error after cleanup:", e)

cleanup_mac_junk_entries()

db_lock = threading.Lock()

def save_db():
    """线程安全且原子地持久化数据库"""
    with db_lock:
        tmp_path = DB_PATH + '.tmp'
        try:
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(store_data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, DB_PATH)
        except Exception as e:
            print("Save db error:", e)

def get_thumb_path(map_id):
    return os.path.join(THUMB_DIR, f"{map_id}.webp")

def infer_is_grid(path_str):
    upper = path_str.replace('/', '\\').upper()
    return ("GRID" in upper) and ("N GRID" not in upper) and ("NO GRID" not in upper) and ("N-GRID" not in upper)

def ensure_tags_registered(tag_names):
    for tname in tag_names:
        tname = str(tname).strip()
        if tname and not any(x["name"].lower() == tname.lower() for x in store_data["tags"]):
            store_data["tags"].append({
                "id": f"tag_{hashlib.md5(tname.encode()).hexdigest()[:8]}",
                "name": tname,
                "color": "#d4af37"
            })

def prune_orphan_refs():
    valid_ids = store_data["maps"]
    store_data["favorites"] = [x for x in store_data.get("favorites", []) if x in valid_ids]
    store_data["stash"] = [x for x in store_data.get("stash", []) if x in valid_ids]

# 扫描逻辑
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.avif', '.jfif', '.bmp', '.tiff'}
DIM_PATTERN = re.compile(r'(\d{1,3})\s*x\s*(\d{1,3})', re.I)

def scan_directory(dir_path, source_id, rel_sub=''):
    results = []
    try:
        for entry in os.scandir(dir_path):
            # 严格忽略 macOS 隐藏资源文件与隐藏文件夹
            if entry.name.startswith('.') or entry.name.startswith('._') or entry.name == '__MACOSX':
                continue
            full_path = entry.path
            sub_rel = os.path.join(rel_sub, entry.name)
            if entry.is_dir(follow_symlinks=False):
                results.extend(scan_directory(full_path, source_id, sub_rel))
            elif entry.is_file():
                ext = os.path.splitext(entry.name)[1].lower()
                if ext in IMAGE_EXTS:
                    try:
                        stat = entry.stat()
                        # 过滤小于 1KB 的非图像垃圾文件 (如 120 字节的 AppleDouble 标签文件)
                        if stat.st_size < 1024:
                            continue
                        clean_name = os.path.splitext(entry.name)[0]
                        dim = ""
                        m = DIM_PATTERN.search(entry.name)
                        if m:
                            dim = f"{m.group(1)}x{m.group(2)}"
                        
                        hash_id = hashlib.md5(f"{full_path}_{stat.st_size}".encode()).hexdigest()[:16]
                        is_grid = infer_is_grid(full_path)
                        
                        results.append({
                            "id": hash_id,
                            "sourceId": source_id,
                            "fullPath": full_path,
                            "diskName": entry.name,
                            "alias": clean_name,
                            "extension": ext,
                            "size": stat.st_size,
                            "mtime": stat.st_mtime,
                            "dimensions": dim,
                            "relativeSub": os.path.dirname(sub_rel),
                            "category": os.path.basename(os.path.dirname(full_path)) or "未归类",
                            "tags": [],
                            "isGrid": is_grid
                        })
                    except Exception as err:
                        pass
    except Exception as e:
        print("Scan err:", e)
    return results

main_window = None

def ask_native_directory():
    """唤起 Windows 原生系统文件夹选择器"""
    global main_window
    try:
        if main_window:
            res = main_window.create_file_dialog(webview.FileDialog.FOLDER)
            if res and len(res) > 0:
                return res[0]
    except Exception as e:
        print("webview dialog error:", e)
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        folder = filedialog.askdirectory()
        root.destroy()
        return folder or ""
    except Exception as e:
        print("tkinter dialog error:", e)
    return ""

# 本地轻量 Web 服务
class MapDeckHTTPHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIST_DIR, **kwargs)

    def _send_json(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self):
        length = int(self.headers.get('content-length', 0))
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode('utf-8'))
        except Exception:
            return {}

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)

        if parsed.path == '/api/data':
            with db_lock:
                payload = json.dumps(store_data, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        elif parsed.path == '/api/select-folder':
            self._send_json({"folder": ask_native_directory()})
            return

        elif parsed.path == '/api/backup/export':
            with db_lock:
                payload = json.dumps(store_data, ensure_ascii=False, indent=2).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Disposition', 'attachment; filename="mapdeck_backup.json"')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        elif parsed.path == '/thumbnail':
            # 极速缩略图服务：优先从 WebP 缓存返回，若无则使用 Pillow 即时生成高质量缩略图
            map_id = qs.get('id', [''])[0]
            fp = qs.get('path', [''])[0]
            if not fp or not os.path.exists(fp):
                self.send_error(404, "Image not found")
                return

            if not map_id:
                map_id = hashlib.md5(fp.encode()).hexdigest()[:16]

            thumb_path = get_thumb_path(map_id)
            if os.path.exists(thumb_path) and os.path.getsize(thumb_path) > 0:
                self.send_response(200)
                self.send_header('Content-Type', 'image/webp')
                self.send_header('Cache-Control', 'public, max-age=604800')
                self.end_headers()
                with open(thumb_path, 'rb') as f:
                    self.wfile.write(f.read())
                return

            # 不存在缓存，使用 Pillow 生成缩略图
            try:
                with Image.open(fp) as img:
                    img = img.convert('RGB')
                    img.thumbnail((420, 420), Image.Resampling.LANCZOS)
                    img.save(thumb_path, 'WEBP', quality=82)
                
                self.send_response(200)
                self.send_header('Content-Type', 'image/webp')
                self.send_header('Cache-Control', 'public, max-age=604800')
                self.end_headers()
                with open(thumb_path, 'rb') as f:
                    self.wfile.write(f.read())
                return
            except Exception as e:
                # 若缩略图生成失败，回退到原图
                self.serve_raw_image(fp)
                return

        elif parsed.path == '/raw-image':
            fp = qs.get('path', [''])[0]
            self.serve_raw_image(fp)
            return

        super().do_GET()

    def serve_raw_image(self, fp):
        if fp and os.path.exists(fp):
            self.send_response(200)
            ext = os.path.splitext(fp)[1].lower()
            mime = 'image/jpeg'
            if ext == '.png': mime = 'image/png'
            elif ext == '.webp': mime = 'image/webp'
            elif ext == '.bmp': mime = 'image/bmp'
            elif ext == '.avif': mime = 'image/avif'
            elif ext in ('.tiff', '.tif'): mime = 'image/tiff'
            elif ext in ('.jfif', '.jpg', '.jpeg'): mime = 'image/jpeg'
            self.send_header('Content-Type', mime)
            self.send_header('Cache-Control', 'public, max-age=86400')
            self.end_headers()
            with open(fp, 'rb') as f:
                shutil.copyfileobj(f, self.wfile)
        else:
            self.send_error(404, "Image not found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        body = self._read_json_body()

        if parsed.path == '/api/sources':
            folder = body.get('folderPath', '').strip()
            if not folder or not os.path.exists(folder):
                self.send_error(400, "Folder does not exist")
                return
            source_id = f"src_{int(hashlib.md5(folder.encode()).hexdigest()[:8], 16)}"
            # 避免重复添加相同目录
            for s in store_data["sources"]:
                if os.path.abspath(s["path"]).lower() == os.path.abspath(folder).lower():
                    self._send_json({"source": s, "count": 0, "alreadyExists": True})
                    return

            new_src = {"id": source_id, "name": os.path.basename(folder) or folder, "path": folder}
            store_data["sources"].append(new_src)
            scanned = scan_directory(folder, source_id)
            for item in scanned:
                if item["id"] not in store_data["maps"]:
                    store_data["maps"][item["id"]] = item
            save_db()
            self._send_json({"source": new_src, "count": len(scanned)})
            return

        elif parsed.path == '/api/sources/init-defaults':
            added_sources = []
            if not store_data["sources"]:
                for folder in [r'e:\地图\GRID', r'e:\地图\N GRID']:
                    if os.path.exists(folder):
                        source_id = f"src_{int(hashlib.md5(folder.encode()).hexdigest()[:8], 16)}"
                        new_src = {"id": source_id, "name": os.path.basename(folder) or folder, "path": folder}
                        store_data["sources"].append(new_src)
                        for item in scan_directory(folder, source_id):
                            if item["id"] not in store_data["maps"]:
                                store_data["maps"][item["id"]] = item
                        added_sources.append(new_src)
                if added_sources:
                    save_db()
            self._send_json({"initialized": len(added_sources) > 0, "sources": added_sources})
            return

        elif parsed.path == '/api/backup/import':
            if not isinstance(body, dict) or "maps" not in body or "tags" not in body:
                self._send_json({"success": False, "message": "无效的备份文件格式"}, status=400)
                return
            with db_lock:
                for key in ["sources", "categories", "tags", "favorites", "stash", "maps"]:
                    if key in body and isinstance(body[key], type(store_data[key])):
                        store_data[key] = body[key]
                if "settings" in body and isinstance(body["settings"], dict):
                    store_data["settings"].update(body["settings"])
            save_db()
            self._send_json({
                "success": True,
                "mapsCount": len(store_data["maps"]),
                "tagsCount": len(store_data["tags"])
            })
            return

        elif parsed.path == '/api/scan':
            added = 0
            pruned = 0
            # 1. 扫描并录入磁盘新增文件
            for src in store_data["sources"]:
                if os.path.exists(src["path"]):
                    scanned = scan_directory(src["path"], src["id"])
                    for item in scanned:
                        if item["id"] not in store_data["maps"]:
                            store_data["maps"][item["id"]] = item
                            added += 1

            # 2. 校验已有条目：物理文件已被删除或移走的记录自动清理
            for mid in list(store_data["maps"].keys()):
                m = store_data["maps"][mid]
                fp = m.get("fullPath", "")
                if not fp or not os.path.exists(fp):
                    del store_data["maps"][mid]
                    pruned += 1

            if pruned > 0:
                prune_orphan_refs()
            save_db()
            self._send_json({"total": len(store_data["maps"]), "added": added, "pruned": pruned})
            return

        elif parsed.path == '/api/open-explorer':
            fp = body.get('filePath', '')
            if fp and os.path.exists(fp):
                norm_fp = os.path.abspath(fp)
                subprocess.Popen(f'explorer.exe /select,"{norm_fp}"')
            self.send_response(200)
            self.end_headers()
            return

        elif parsed.path == '/api/open-url':
            url = body.get('url', '').strip()
            if url:
                import webbrowser
                webbrowser.open(url)
            self.send_response(200)
            self.end_headers()
            return

        elif parsed.path == '/api/tags':
            name = body.get('name', '').strip()
            color = body.get('color', '#d4af37').strip()
            if not name:
                self.send_error(400, "Tag name required")
                return
            new_tag = {"id": f"tag_{hashlib.md5(name.encode()).hexdigest()[:8]}", "name": name, "color": color}
            # 如果已有同名标签则更新颜色
            found = False
            for t in store_data["tags"]:
                if t["name"].lower() == name.lower():
                    t["color"] = color
                    new_tag = t
                    found = True
                    break
            if not found:
                store_data["tags"].append(new_tag)
            save_db()
            self._send_json(new_tag)
            return

        elif parsed.path == '/api/settings':
            store_data["settings"].update(body)
            save_db()
            self._send_json(store_data["settings"])
            return

        elif parsed.path == '/api/favorites':
            map_ids = body.get('mapIds', [])
            map_id = body.get('mapId', '')
            action = body.get('action', '')
            is_fav = body.get('isFavorite', None)
            if "favorites" not in store_data:
                store_data["favorites"] = []
            fav_set = set(store_data["favorites"])

            if map_ids and action:
                if action == 'add':
                    for mid in map_ids:
                        fav_set.add(mid)
                elif action == 'remove':
                    for mid in map_ids:
                        fav_set.discard(mid)
            elif map_id:
                if is_fav is None:
                    if map_id in fav_set:
                        fav_set.remove(map_id)
                    else:
                        fav_set.add(map_id)
                elif is_fav:
                    fav_set.add(map_id)
                else:
                    fav_set.discard(map_id)

            store_data["favorites"] = list(fav_set)
            save_db()
            self._send_json({"success": True, "favorites": store_data["favorites"]})
            return

        elif parsed.path == '/api/stash':
            map_ids = body.get('mapIds', [])
            action = body.get('action', 'toggle') # 'add', 'remove', 'clear', 'toggle'
            if "stash" not in store_data:
                store_data["stash"] = []
            if action == 'clear':
                store_data["stash"] = []
            elif action == 'add':
                cur = set(store_data["stash"])
                for mid in map_ids:
                    if mid not in cur:
                        store_data["stash"].append(mid)
            elif action == 'remove':
                rm = set(map_ids)
                store_data["stash"] = [x for x in store_data["stash"] if x not in rm]
            elif action == 'toggle':
                cur = set(store_data["stash"])
                for mid in map_ids:
                    if mid in cur:
                        store_data["stash"] = [x for x in store_data["stash"] if x != mid]
                    else:
                        store_data["stash"].append(mid)
            save_db()
            self._send_json({"success": True, "stash": store_data["stash"]})
            return

        elif parsed.path == '/api/maps/batch-tags':
            # 批量打标与标签剥离
            map_ids = body.get('mapIds', [])
            action = body.get('action', 'add') # 'add', 'remove', 'set'
            tags = body.get('tags', []) # 标签名称列表
            
            for mid in map_ids:
                if mid in store_data["maps"]:
                    cur_tags = set(store_data["maps"][mid].get("tags", []))
                    if action == 'add':
                        for t in tags: cur_tags.add(t)
                    elif action == 'remove':
                        for t in tags: cur_tags.discard(t)
                    elif action == 'set':
                        cur_tags = set(tags)
                    store_data["maps"][mid]["tags"] = list(cur_tags)

            # 自动将所有操作的标签持久化注册到全局库
            ensure_tags_registered(tags)
            save_db()
            self._send_json({"success": True, "count": len(map_ids), "tags": store_data["tags"]})
            return

        elif parsed.path == '/api/maps/batch-move':
            # 物理整理移动：
            # 只有用户在界面上明确选择移动到指定目录时才执行磁盘搬迁，且内建防重名覆盖机制。
            map_ids = body.get('mapIds', [])
            target_dir = body.get('targetDir', '').strip()
            if not target_dir or not map_ids:
                self.send_error(400, "Invalid parameters")
                return

            try:
                os.makedirs(target_dir, exist_ok=True)
            except Exception as e:
                self.send_error(500, f"Cannot create target directory: {str(e)}")
                return

            moved_items = []
            failed_items = []

            for mid in map_ids:
                item = store_data["maps"].get(mid)
                if not item:
                    continue
                old_path = item.get("fullPath", "")
                if not os.path.exists(old_path):
                    failed_items.append({"id": mid, "reason": "源文件不存在"})
                    continue

                disk_name = item.get("diskName", os.path.basename(old_path))
                base, ext = os.path.splitext(disk_name)
                target_path = os.path.join(target_dir, disk_name)

                # 内建防重名覆盖机制：如果同名文件已存在，递增命名 (1), (2)...
                counter = 1
                while os.path.exists(target_path) and os.path.abspath(target_path).lower() != os.path.abspath(old_path).lower():
                    target_path = os.path.join(target_dir, f"{base} ({counter}){ext}")
                    counter += 1

                try:
                    if os.path.abspath(target_path).lower() == os.path.abspath(old_path).lower():
                        # 已经在目标目录下，无需移动
                        continue
                    # 若文件不在同一磁盘分区或同目录下进行移动
                    shutil.move(old_path, target_path)
                    new_disk_name = os.path.basename(target_path)
                    
                    item["fullPath"] = target_path
                    item["diskName"] = new_disk_name
                    item["category"] = os.path.basename(target_dir) or "已归档"
                    
                    # 若目标目录属于已导入的某个源目录，同步更新 sourceId
                    norm_target_abs = os.path.abspath(target_dir).lower()
                    for src in store_data.get("sources", []):
                        src_abs = os.path.abspath(src.get("path", "")).lower()
                        if src_abs and (norm_target_abs == src_abs or norm_target_abs.startswith(src_abs + os.sep)):
                            item["sourceId"] = src["id"]
                            break
                    
                    # 更新网格规格推断
                    item["isGrid"] = infer_is_grid(target_path)
                    
                    moved_items.append({
                        "id": mid,
                        "oldPath": old_path,
                        "newPath": target_path,
                        "newDiskName": new_disk_name
                    })
                except Exception as e:
                    failed_items.append({"id": mid, "reason": str(e)})

            save_db()
            self._send_json({
                "success": True,
                "movedCount": len(moved_items),
                "failedCount": len(failed_items),
                "moved": moved_items,
                "failed": failed_items
            })
            return

        elif parsed.path == '/api/maps/batch-delete':
            # 支持三种删除层级：
            # 1) 'favorite_remove': 仅取消收藏
            # 2) 'index': 仅从软件索引中移除，保留物理文件
            # 3) 'recycle': 将物理文件移至 Windows 回收站，并清除软件索引
            map_ids = body.get('mapIds', [])
            mode = body.get('mode', 'index')
            if not map_ids:
                self.send_error(400, "Invalid parameters")
                return

            if mode == 'favorite_remove':
                rm_set = set(map_ids)
                store_data["favorites"] = [x for x in store_data.get("favorites", []) if x not in rm_set]
                save_db()
                self._send_json({
                    "success": True,
                    "mode": mode,
                    "removedCount": len(map_ids),
                    "favorites": store_data["favorites"]
                })
                return

            deleted_count = 0
            failed_items = []
            removed_ids = set()

            for mid in map_ids:
                item = store_data["maps"].get(mid)
                if not item:
                    continue
                fpath = item.get("fullPath", "")
                if mode == 'recycle':
                    if fpath and os.path.exists(fpath):
                        try:
                            move_to_recycle_bin(fpath)
                        except Exception as e:
                            failed_items.append({"id": mid, "path": fpath, "reason": str(e)})
                            continue
                    # 清理对应缩略图缓存 (.webp)
                    thumb_path = get_thumb_path(mid)
                    if os.path.exists(thumb_path):
                        try:
                            os.remove(thumb_path)
                        except Exception:
                            pass

                del store_data["maps"][mid]
                removed_ids.add(mid)
                deleted_count += 1

            if removed_ids:
                prune_orphan_refs()

            save_db()
            self._send_json({
                "success": True,
                "mode": mode,
                "deletedCount": deleted_count,
                "failedCount": len(failed_items),
                "failed": failed_items
            })
            return

        self.send_error(404)

    def do_PATCH(self):
        parsed = urllib.parse.urlparse(self.path)
        body = self._read_json_body()
        parts = parsed.path.strip('/').split('/')

        if len(parts) >= 3 and parts[0] == 'api' and parts[1] == 'maps':
            map_id = parts[2]
            action = parts[3] if len(parts) > 3 else ''
            if map_id in store_data["maps"]:
                if action == 'alias':
                    store_data["maps"][map_id]["alias"] = body.get('alias', '')
                    save_db()
                    self._send_json({"success": True})
                    return
                elif action == 'tags':
                    new_tags = body.get('tags', [])
                    store_data["maps"][map_id]["tags"] = new_tags
                    if 'isGrid' in body:
                        store_data["maps"][map_id]["isGrid"] = bool(body['isGrid'])
                    else:
                        if '有网格' in new_tags:
                            store_data["maps"][map_id]["isGrid"] = True
                        elif '无网格' in new_tags:
                            store_data["maps"][map_id]["isGrid"] = False
                    ensure_tags_registered(new_tags)
                    save_db()
                    self._send_json({"success": True, "tags": store_data["tags"]})
                    return

        elif len(parts) >= 2 and parts[0] == 'api' and parts[1] == 'tags':
            # 修改标签属性（名称或颜色）
            tag_id = body.get('id', '')
            new_name = body.get('name', '').strip()
            new_color = body.get('color', '').strip()
            
            for t in store_data["tags"]:
                if t["id"] == tag_id:
                    old_name = t["name"]
                    if new_name:
                        t["name"] = new_name
                        if old_name != new_name:
                            for m in store_data["maps"].values():
                                if "tags" in m and old_name in m["tags"]:
                                    m["tags"] = [new_name if x == old_name else x for x in m["tags"]]
                    if new_color:
                        t["color"] = new_color
                    break
            save_db()
            self._send_json({"success": True})
            return

        self.send_error(404)

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        parts = parsed.path.strip('/').split('/')
        if len(parts) >= 3 and parts[0] == 'api':
            target_type = parts[1]
            target_id = parts[2]
            if target_type == 'sources':
                store_data["sources"] = [s for s in store_data["sources"] if s["id"] != target_id]
                store_data["maps"] = {k: v for k, v in store_data["maps"].items() if v.get("sourceId") != target_id}
                prune_orphan_refs()
                save_db()
                self._send_json({"success": True})
                return
            elif target_type == 'tags':
                del_tag_name = ""
                for t in store_data["tags"]:
                    if t["id"] == target_id:
                        del_tag_name = t["name"]
                        break
                store_data["tags"] = [t for t in store_data["tags"] if t["id"] != target_id]
                if del_tag_name:
                    for m in store_data["maps"].values():
                        if "tags" in m and del_tag_name in m["tags"]:
                            m["tags"] = [x for x in m["tags"] if x != del_tag_name]
                save_db()
                self._send_json({"success": True})
                return
        self.send_error(404)

def find_free_port(start_port=38888):
    import socket
    port = start_port
    while port < 39999:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('127.0.0.1', port)) != 0:
                return port
        port += 1
    return start_port

SERVER_PORT = find_free_port(38888)

def run_server():
    server = ThreadingHTTPServer(('127.0.0.1', SERVER_PORT), MapDeckHTTPHandler)
    server.serve_forever()

if __name__ == '__main__':
    t = threading.Thread(target=run_server, daemon=True)
    t.start()

    # 启动原生独立 GUI 窗口 (基于微软原生 Edge WebView2 引擎，零浏览器标签痕迹)
    main_window = webview.create_window(
        title='不咕鸟地图管理',
        url=f'http://127.0.0.1:{SERVER_PORT}',
        width=1400,
        height=900,
        min_size=(1050, 680),
        background_color='#141414'
    )
    webview.start()
