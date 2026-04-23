import sys
import customtkinter as ctk
from telethon import TelegramClient, events
from telethon.tl.types import InputMessagesFilterPinned
from telethon.tl.functions.messages import GetBotCallbackAnswerRequest, CheckChatInviteRequest
import asyncio
import re
import threading
import json
import os
import winsound
from plyer import notification

# --- إعدادات الألوان والهوية ---
COLOR_GREEN_LIGHT = "#00FF00" 
COLOR_RED_STOP = "#FF0000"
COLOR_BLUE_ACTIVE = "#007BFF"
COLOR_BG_BLACK = "#000000"
COLOR_PANEL_DARK = "#0A0A0A"
COLOR_START_BTN = "#003300"

ctk.set_appearance_mode("dark")

# ملفات البيانات
CONFIG_V25 = "loay_v25_ultra_config.json"
SESSION_V25 = "loay_v25_session_file"

# كلمات التصفية (يتجاهلها السنايبر)
IGNORE_TAGS = ['🔄', '🅶', 'Used on Google', 'out', '• Used Google: Yes', 'Back', 'Next']

class LoaySniperV25(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- إعدادات النافذة الرئيسية ---
        self.title("🦅 LOAY TACTICAL V25 - FULL PAGE MONITOR")
        self.geometry("1600x1000") 
        self.configure(fg_color=COLOR_BG_BLACK)
        
        # --- بيانات المحرك الأساسية ---
        self.api_id = 38073230
        self.api_hash = "44756a671aee8942cb4dbc17a8191115"
        self.bot_username = "XprepaidsExchangeBot"
        self.stock_invite_hash = '_aBahO_NBONlM2Zk' 
        
        # --- محركات البحث (Regex) ---
        self.re_price = re.compile(r"Price:\s*([\d\.]+)\s*USDT|\$([\d\.]+)", re.IGNORECASE)
        self.re_id_line = re.compile(r"^\d+\.")
        self.re_visa_card = re.compile(r"(\d{15,16})[|:/ \-]*(\d{2}[|:/ \-]*\d{2,4})[|:/ \-]*(\d{3,4})")
        self.re_balance_check = re.compile(r"(Balance|Usd|Your balance|الحساب):?\s*\$?\s*([\d\.]+)", re.IGNORECASE)
        
        # --- متغيرات التحكم بالنظام ---
        self.client = None
        self.is_running = False 
        self.attack_lock = False 
        self.refresh_counter = 0 
        self.radar_is_on = False
        self.sniper_bin_filter = False
        self.radar_bin_filter = False
        
        self.loop = asyncio.new_event_loop()
        
        self.setup_interface_v25()
        self.load_saved_data()
        
        # تشغيل المحرك في الخلفية
        threading.Thread(target=self.run_telegram_engine, daemon=True).start()

    def setup_interface_v25(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=1)

        # ================= [ COLUMN 1: FULL MONITOR ] =================
        self.frame_mon = ctk.CTkFrame(self, fg_color=COLOR_PANEL_DARK, border_width=2, border_color=COLOR_GREEN_LIGHT)
        self.frame_mon.grid(row=0, column=0, padx=10, pady=15, sticky="nsew")
        
        self.lbl_wallet = ctk.CTkLabel(self.frame_mon, text="WALLET: $0.00", font=("Impact", 28), text_color="#FFF")
        self.lbl_wallet.pack(pady=20)

        # هذا الجزء يعرض الآن "الصفحة كاملة"
        self.scroll_monitor = ctk.CTkScrollableFrame(self.frame_mon, height=750, fg_color="#000", border_width=1, border_color="#222")
        self.scroll_monitor.pack(padx=10, pady=10, fill="both", expand=True)

        self.f_nav = ctk.CTkFrame(self.frame_mon, fg_color="transparent")
        self.f_nav.pack(fill="x", pady=20)
        ctk.CTkButton(self.f_nav, text="<< BACK", width=150, height=60, font=("Impact", 20), fg_color="#1a1a1a", command=lambda: self.manual_nav("Back")).pack(side="left", padx=25)
        ctk.CTkButton(self.f_nav, text="NEXT >>", width=150, height=60, font=("Impact", 20), fg_color="#1a1a1a", command=lambda: self.manual_nav("Next")).pack(side="right", padx=25)

        # ================= [ COLUMN 2: SNIPER CONTROL ] =================
        self.frame_snip = ctk.CTkFrame(self, fg_color=COLOR_PANEL_DARK, border_width=2, border_color=COLOR_GREEN_LIGHT)
        self.frame_snip.grid(row=0, column=1, padx=10, pady=15, sticky="nsew")
        
        ctk.CTkLabel(self.frame_snip, text="SNIPER SETTINGS", font=("Impact", 24), text_color=COLOR_GREEN_LIGHT).pack(pady=20)
        
        g = ctk.CTkFrame(self.frame_snip, fg_color="transparent")
        g.pack(pady=10)
        
        self.in_min = ctk.CTkEntry(g, width=145, height=45, placeholder_text="MIN PRICE"); self.in_min.grid(row=0, column=0, padx=10, pady=10)
        self.in_max = ctk.CTkEntry(g, width=145, height=45, placeholder_text="MAX PRICE"); self.in_max.grid(row=0, column=1, padx=10, pady=10)
        self.in_ref = ctk.CTkEntry(g, width=145, height=45, placeholder_text="REF SPEED"); self.in_ref.grid(row=1, column=0, padx=10, pady=10)
        self.in_atk = ctk.CTkEntry(g, width=145, height=45, placeholder_text="ATTACK SHOTS"); self.in_atk.grid(row=1, column=1, padx=10, pady=10)
        self.in_dly = ctk.CTkEntry(g, width=145, height=45, placeholder_text="REQ DELAY"); self.in_dly.grid(row=2, column=0, padx=10, pady=10)
        self.in_bin = ctk.CTkEntry(g, width=145, height=45, placeholder_text="TARGET BINS"); self.in_bin.grid(row=2, column=1, padx=10, pady=10)

        self.sw_auto = ctk.CTkSwitch(self.frame_snip, text="AUTO REFRESH", font=("Impact", 16), progress_color=COLOR_GREEN_LIGHT)
        self.sw_auto.select(); self.sw_auto.pack(pady=10)
        
        f_s_bin = ctk.CTkFrame(self.frame_snip, fg_color="transparent")
        f_s_bin.pack(pady=5)
        self.btn_s_on = ctk.CTkButton(f_s_bin, text="S-BIN: ON", width=120, height=40, command=lambda: self.set_sniper_bin(True))
        self.btn_s_on.grid(row=0, column=0, padx=5)
        self.btn_s_off = ctk.CTkButton(f_s_bin, text="S-BIN: OFF", width=120, height=40, fg_color=COLOR_BLUE_ACTIVE, command=lambda: self.set_sniper_bin(False))
        self.btn_s_off.grid(row=0, column=1, padx=5)

        self.btn_sniper_main = ctk.CTkButton(self.frame_snip, text="START SNIPER", font=("Impact", 36), fg_color=COLOR_START_BTN, height=100, command=self.toggle_sniper_system)
        self.btn_sniper_main.pack(pady=25, padx=40, fill="x")
        
        self.lbl_ref_count = ctk.CTkLabel(self.frame_snip, text="REFRESHES: 0", font=("Consolas", 22, "bold"), text_color=COLOR_GREEN_LIGHT)
        self.lbl_ref_count.pack(pady=5)
        
        self.box_logs = ctk.CTkTextbox(self.frame_snip, height=250, font=("Consolas", 12), fg_color="#000", text_color=COLOR_GREEN_LIGHT)
        self.box_logs.pack(pady=15, padx=15, fill="both", expand=True)

        # ================= [ COLUMN 3: RADAR SYSTEM ] =================
        self.frame_radar = ctk.CTkFrame(self, fg_color=COLOR_PANEL_DARK, border_width=2, border_color=COLOR_GREEN_LIGHT)
        self.frame_radar.grid(row=0, column=2, padx=10, pady=15, sticky="nsew")
        
        ctk.CTkLabel(self.frame_radar, text="RADAR SYSTEM", font=("Impact", 24), text_color=COLOR_GREEN_LIGHT).pack(pady=20)
        
        f_r_bin = ctk.CTkFrame(self.frame_radar, fg_color="transparent")
        f_r_bin.pack(pady=5)
        self.btn_r_on = ctk.CTkButton(f_r_bin, text="R-BIN: ON", width=120, height=40, command=lambda: self.set_radar_bin(True))
        self.btn_r_on.grid(row=0, column=0, padx=5)
        self.btn_r_off = ctk.CTkButton(f_r_bin, text="R-BIN: OFF", width=120, height=40, fg_color=COLOR_BLUE_ACTIVE, command=lambda: self.set_radar_bin(False))
        self.btn_r_off.grid(row=0, column=1, padx=5)

        ctk.CTkLabel(self.frame_radar, text="[ CHANNEL FEED ]", font=("Impact", 16), text_color="#555").pack(pady=5)
        self.box_radar = ctk.CTkTextbox(self.frame_radar, font=("Consolas", 15), fg_color="#000", text_color=COLOR_GREEN_LIGHT)
        self.box_radar.pack(pady=10, padx=15, fill="both", expand=True)
        
        self.btn_radar_main = ctk.CTkButton(self.frame_radar, text="START RADAR", font=("Impact", 32), fg_color=COLOR_START_BTN, height=100, command=self.toggle_radar_system)
        self.btn_radar_main.pack(pady=25, padx=40, fill="x")

    # --- وظائف التنبيه الصوتي والإشعارات ---
    def trigger_notifications(self, title, message, alert_type="hit"):
        # إشعار الويندوز
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="LOAY V25",
                timeout=10
            )
        except: pass
        
        # أصوات التنبيه
        if alert_type == "hit":
            winsound.Beep(2500, 1000) # صيدة
        elif alert_type == "confirm":
            winsound.Beep(1500, 500) # تأكيد
        else:
            winsound.Beep(800, 300) # نظام

    # --- وظائف التحكم (Logic) ---
    def set_sniper_bin(self, val):
        self.sniper_bin_filter = val
        self.btn_s_on.configure(fg_color=COLOR_BLUE_ACTIVE if val else "#1f538d")
        self.btn_s_off.configure(fg_color=COLOR_BLUE_ACTIVE if not val else "#1f538d")

    def set_radar_bin(self, val):
        self.radar_bin_filter = val
        self.btn_r_on.configure(fg_color=COLOR_BLUE_ACTIVE if val else "#1f538d")
        self.btn_r_off.configure(fg_color=COLOR_BLUE_ACTIVE if not val else "#1f538d")

    def toggle_radar_system(self):
        self.radar_is_on = not self.radar_is_on
        self.btn_radar_main.configure(text="STOP RADAR" if self.radar_is_on else "START RADAR", 
                                      fg_color=COLOR_BLUE_ACTIVE if self.radar_is_on else COLOR_START_BTN)
        self.log(f">> RADAR {'ACTIVE' if self.radar_is_on else 'OFFLINE'}")

    def toggle_sniper_system(self):
        self.is_running = not self.is_running
        self.btn_sniper_main.configure(text="STOP ENGINE" if self.is_running else "START ENGINE", 
                                       fg_color=COLOR_RED_STOP if self.is_running else COLOR_START_BTN)
        self.save_current_settings()
        self.log(f">> SNIPER {'RUNNING' if self.is_running else 'STOPPED'}")

    # --- محرك التليجرام ---
    def run_telegram_engine(self):
        asyncio.set_event_loop(self.loop)
        self.client = TelegramClient(SESSION_V25, self.api_id, self.api_hash)
        
        async def task():
            await self.client.start(phone=lambda: self.show_input_dialog("LOGIN", "PHONE:"))
            self.log(">> ✅ CONNECTION ESTABLISHED")
            
            try:
                inv = await self.client(CheckChatInviteRequest(self.stock_invite_hash))
                chan_id = inv.chat.id
            except: chan_id = f'https://t.me/+{self.stock_invite_hash}'

            @self.client.on(events.NewMessage(chats=chan_id))
            async def on_radar_msg(ev):
                self.after(0, lambda: self.update_radar_ui(ev.raw_text))
                if self.radar_is_on and self.is_running:
                    text_low = ev.raw_text.lower()
                    if any(s in text_low for s in IGNORE_TAGS): return
                    
                    bins = [b.strip() for b in self.in_bin.get().split(",") if b.strip()]
                    is_match = any(b in text_low for b in bins) if bins else True
                    
                    if not self.radar_bin_filter or is_match:
                        price_match = self.re_price.search(text_low)
                        if price_match:
                            p_val = float(price_match.group(1) or price_match.group(2))
                            if float(self.in_min.get() or 0) <= p_val <= float(self.in_max.get() or 100):
                                await self.trigger_refresh()

            @self.client.on(events.NewMessage(from_users=self.bot_username))
            @self.client.on(events.MessageEdited(from_users=self.bot_username))
            async def on_bot_msg(ev):
                v_hit = self.re_visa_card.search(ev.raw_text)
                if v_hit: 
                    self.after(0, lambda: self.show_hit_popup(v_hit.group(0)))
                    self.trigger_notifications("🎯 VISA SECURED", v_hit.group(0), "hit")
                
                if "Confirm" in ev.raw_text or "Successful" in ev.raw_text:
                    self.after(0, lambda: self.show_confirm_popup(ev.raw_text))
                    self.trigger_notifications("⚠️ ACTION REQUIRED", "New Bot Interaction Detected", "confirm")
                
                bal = self.re_balance_check.search(ev.raw_text)
                if bal: self.after(0, lambda: self.lbl_wallet.configure(text=f"WALLET: ${bal.group(2)}"))
                
                self.after(0, lambda: self.render_full_page(ev.message))
                if self.is_running: await self.process_snipe(ev.message)

            while True:
                if self.is_running and self.sw_auto.get():
                    await self.trigger_refresh()
                await asyncio.sleep(float(self.in_ref.get() or 0.8))

        self.loop.run_until_complete(task())

    async def process_snipe(self, msg):
        if self.attack_lock or not self.is_running: return
        try:
            self.attack_lock = True
            lines = msg.raw_text.split('\n')
            btns = [b.data for r in msg.buttons for b in r if b.data and b'purchase_' in b.data]
            f_bins = [f.strip() for f in self.in_bin.get().split(",") if f.strip()]
            
            for i, line in enumerate(lines):
                if self.re_id_line.match(line) and not any(s in line for s in IGNORE_TAGS):
                    pm = self.re_price.search(line)
                    if pm:
                        val = float(pm.group(1) or pm.group(2))
                        if float(self.in_min.get() or 0) <= val <= float(self.in_max.get() or 100):
                            
                            bin_ok = any(b in line for b in f_bins) if f_bins else False
                            if not self.sniper_bin_filter or bin_ok:
                                idx = sum(1 for j in range(i) if lines[j] and self.re_id_line.match(lines[j]))
                                if idx < len(btns):
                                    self.log(f"🔥 ATTACKING: {line}")
                                    for _ in range(int(self.in_atk.get() or 12)):
                                        asyncio.create_task(self.client(GetBotCallbackAnswerRequest(peer=msg.peer_id, msg_id=msg.id, data=btns[idx])))
                                        if float(self.in_dly.get() or 0) > 0: await asyncio.sleep(float(self.in_dly.get()))
                                    
                                    await asyncio.sleep(2.5) 
                                    self.attack_lock = False
                                    return
            self.attack_lock = False
        except: self.attack_lock = False

    async def trigger_refresh(self):
        try:
            p = await self.client.get_messages(self.bot_username, filter=InputMessagesFilterPinned(), limit=1)
            if p and p[0].buttons:
                for r, row in enumerate(p[0].buttons):
                    for c, b in enumerate(row):
                        if '🔄' in b.text or 'refresh' in b.text.lower():
                            await p[0].click(r, c)
                            self.refresh_counter += 1
                            self.after(0, lambda: self.lbl_ref_count.configure(text=f"REFRESHES: {self.refresh_counter}"))
                            return
        except: pass

    def manual_nav(self, word):
        asyncio.run_coroutine_threadsafe(self.nav_logic(word), self.loop)
        
    async def nav_logic(self, word):
        try:
            p = await self.client.get_messages(self.bot_username, filter=InputMessagesFilterPinned(), limit=1)
            if p and p[0].buttons:
                for row in p[0].buttons:
                    for btn in row:
                        if word.lower() in btn.text.lower():
                            await btn.click(); return
            l = await self.client.get_messages(self.bot_username, limit=1)
            if l and l[0].buttons:
                for row in l[0].buttons:
                    for btn in row:
                        if word.lower() in btn.text.lower():
                            await btn.click(); return
        except: pass

    def render_full_page(self, msg):
        for w in self.scroll_monitor.winfo_children(): w.destroy()
        
        full_text_box = ctk.CTkTextbox(self.scroll_monitor, height=200, font=("Consolas", 14), fg_color="#111", text_color="#ccc")
        full_text_box.pack(fill="x", padx=10, pady=10)
        full_text_box.insert("1.0", msg.raw_text)
        full_text_box.configure(state="disabled")

        lines = msg.raw_text.split('\n')
        b_data = [b.data for r in msg.buttons for b in r if b.data and b'purchase_' in b.data]
        ptr = 0
        for l in lines:
            if self.re_id_line.match(l):
                row = ctk.CTkFrame(self.scroll_monitor, fg_color="transparent"); row.pack(fill="x", pady=2)
                sold = any(s in l for s in IGNORE_TAGS); clr = COLOR_RED_STOP if sold else COLOR_GREEN_LIGHT
                ctk.CTkLabel(row, text=l, font=("Consolas", 13, "bold"), text_color=clr).pack(side="left", padx=10)
                if ptr < len(b_data):
                    ctk.CTkButton(row, text="BUY", width=80, height=32, font=("Impact", 12), 
                                  command=lambda d=b_data[ptr], m=msg: self.manual_purchase(d, m)).pack(side="right", padx=15)
                    ptr += 1

    def manual_purchase(self, d, m): 
        asyncio.run_coroutine_threadsafe(self.client(GetBotCallbackAnswerRequest(peer=m.peer_id, msg_id=m.id, data=d)), self.loop)

    def show_hit_popup(self, data):
        w = ctk.CTkToplevel(self); w.geometry("500x500"); w.attributes("-topmost", True)
        ctk.CTkLabel(w, text="🎯 SECURED TARGET", font=("Impact", 24), text_color=COLOR_GREEN_LIGHT).pack(pady=20)
        t = ctk.CTkTextbox(w, fg_color="#000", text_color=COLOR_GREEN_LIGHT, font=("Consolas", 18, "bold"))
        t.pack(fill="both", expand=True, padx=20, pady=10); t.insert("1.0", data)

    def show_confirm_popup(self, txt):
        p = ctk.CTkToplevel(self); p.geometry("600x600"); p.attributes("-topmost", True)
        ctk.CTkLabel(p, text="⚠️ ACTION REQUIRED", text_color=COLOR_RED_STOP, font=("Impact", 30)).pack(pady=20)
        bx = ctk.CTkTextbox(p, height=350, font=("Consolas", 16)); bx.pack(fill="both", padx=25); bx.insert("end", txt)
        bf = ctk.CTkFrame(p, fg_color="transparent"); bf.pack(pady=30)
        ctk.CTkButton(bf, text="CONFIRM", fg_color="#004400", width=230, height=75, font=("Impact", 22), command=lambda: self.pop_nav("Confirm", p)).grid(row=0, column=0, padx=20)
        ctk.CTkButton(bf, text="CANCEL", fg_color="#440000", width=230, height=75, font=("Impact", 22), command=lambda: self.pop_nav("Cancel", p)).grid(row=0, column=1, padx=20)

    def pop_nav(self, act, win):
        asyncio.run_coroutine_threadsafe(self.nav_logic(act), self.loop)
        win.destroy()

    def log(self, t): self.box_logs.insert("end", f"> {t}\n"); self.box_logs.see("end")
    def update_radar_ui(self, t): self.box_radar.insert("end", f"[*] {t}\n{'-'*45}\n"); self.box_radar.see("end")
    def show_input_dialog(self, ti, tx): return ctk.CTkInputDialog(text=tx, title=ti).get_input()

    def save_current_settings(self):
        data = {"min": self.in_min.get(), "max": self.in_max.get(), "bins": self.in_bin.get(), "atk": self.in_atk.get(), "ref": self.in_ref.get(), "dly": self.in_dly.get(), "s_bin": self.sniper_bin_filter, "r_bin": self.radar_bin_filter}
        with open(CONFIG_V25, "w") as f: json.dump(data, f)
        
    def load_saved_data(self):
        if os.path.exists(CONFIG_V25):
            try:
                with open(CONFIG_V25, "r") as f:
                    c = json.load(f)
                    self.in_min.insert(0, c.get("min", "5")); self.in_max.insert(0, c.get("max", "25"))
                    self.in_bin.insert(0, c.get("bins", "")); self.in_atk.insert(0, c.get("atk", "12"))
                    self.in_ref.insert(0, c.get("ref", "0.8")); self.in_dly.insert(0, c.get("dly", "0.0"))
                    self.set_sniper_bin(c.get("s_bin", False)); self.set_radar_bin(c.get("r_bin", False))
            except: pass

if __name__ == "__main__":
    app = LoaySniperV25(); app.mainloop()