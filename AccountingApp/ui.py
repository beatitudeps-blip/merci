import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
from config import load_config, save_config, get_base_path
from logic import deduplicate_data, aggregate_data, generate_report_csv, generate_fj_rows, write_fj_csv

class ScrollableFrame(ttk.Frame):
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
        canvas = tk.Canvas(self)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, config):
        super().__init__(parent)
        self.title("設定")
        self.geometry("700x600")
        self.config_data = config
        self.store_entries = {}
        self.account_entries = {}
        
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)
        
        self.create_store_tab()
        self.create_account_tab()
        
        # Buttons at the bottom
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill='x', padx=10, pady=10)
        ttk.Button(btn_frame, text="閉じる", command=self.destroy).pack(side='right', padx=5)
        ttk.Button(btn_frame, text="保存", command=self.save_settings).pack(side='right')

    def create_store_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="店舗マッピング")
        
        lbl = ttk.Label(tab, text="【編集】 弥生会計で設定されている店舗名(左)に対応するFooding Journalの店舗コード（右）を入力してください。", justify='left')
        lbl.pack(anchor='w', padx=5, pady=5)
        
        scroll = ScrollableFrame(tab)
        scroll.pack(fill='both', expand=True, padx=5, pady=5)
        frame = scroll.scrollable_frame
        
        ttk.Label(frame, text="店舗名", font=('bold')).grid(row=0, column=0, padx=5, pady=5, sticky='w')
        ttk.Label(frame, text="店舗コード", font=('bold')).grid(row=0, column=1, padx=5, pady=5, sticky='w')
        
        current_map = self.config_data.get("store_mapping", {})
        sorted_keys = sorted(current_map.keys())
        
        for i, key in enumerate(sorted_keys):
            r = i + 1
            ttk.Label(frame, text=key).grid(row=r, column=0, padx=5, pady=2, sticky='w')
            entry = ttk.Entry(frame, width=20)
            entry.insert(0, str(current_map[key]))
            entry.grid(row=r, column=1, padx=5, pady=2, sticky='w')
            self.store_entries[key] = entry

    def create_account_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="勘定科目マッピング")
        
        lbl = ttk.Label(tab, text="【編集】 勘定科目 (左) に対応する 集計科目 (右) を入力してください。", justify='left')
        lbl.pack(anchor='w', padx=5, pady=5)
        
        scroll = ScrollableFrame(tab)
        scroll.pack(fill='both', expand=True, padx=5, pady=5)
        frame = scroll.scrollable_frame
        
        ttk.Label(frame, text="勘定科目", font=('bold')).grid(row=0, column=0, padx=5, pady=5, sticky='w')
        ttk.Label(frame, text="集計科目", font=('bold')).grid(row=0, column=1, padx=5, pady=5, sticky='w')
        
        current_map = self.config_data.get("account_mapping", {})
        sorted_keys = sorted(current_map.keys())
        
        for i, key in enumerate(sorted_keys):
            r = i + 1
            ttk.Label(frame, text=key).grid(row=r, column=0, padx=5, pady=2, sticky='w')
            entry = ttk.Entry(frame, width=30)
            entry.insert(0, str(current_map[key]))
            entry.grid(row=r, column=1, padx=5, pady=2, sticky='w')
            self.account_entries[key] = entry

    def save_settings(self):
        # Store Mapping
        new_store_map = {}
        for key, entry in self.store_entries.items():
            new_store_map[key] = entry.get().strip()
            
        # Account Mapping
        new_account_map = {}
        for key, entry in self.account_entries.items():
            new_account_map[key] = entry.get().strip()
            
        self.config_data["store_mapping"] = new_store_map
        self.config_data["account_mapping"] = new_account_map
        
        save_config(self.config_data)
        messagebox.showinfo("保存", "設定を保存しました。")

class ConfirmationDialog(tk.Toplevel):
    def __init__(self, parent, aggregation, report_path):
        super().__init__(parent)
        self.title("集計結果確認")
        self.geometry("800x600")
        self.result = False
        
        ttk.Label(self, text=f"集計結果 (保存先: {report_path})").pack(pady=10)
        
        # Treeview
        columns = ("date", "store", "account", "amount")
        tree = ttk.Treeview(self, columns=columns, show='headings')
        tree.heading("date", text="日付")
        tree.heading("store", text="店舗名")
        tree.heading("account", text="勘定科目")
        tree.heading("amount", text="金額")
        
        tree.column("date", width=100)
        tree.column("store", width=150)
        tree.column("account", width=150)
        tree.column("amount", width=100, anchor='e')
        
        tree.pack(expand=True, fill='both', padx=10, pady=5)
        
        # Add data
        sorted_keys = sorted(aggregation.keys())
        for key in sorted_keys:
            date_str, _, store_name, account = key
            amount = aggregation[key]
            tree.insert("", "end", values=(date_str, store_name, account, f"{amount:,}"))
            
        # Buttons
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="処理を継続 (Fooding Journal用ファイル作成)", command=self.on_continue).pack(side='right')
        ttk.Button(btn_frame, text="処理を中止", command=self.on_cancel).pack(side='right', padx=10)

    def on_continue(self):
        self.result = True
        self.destroy()
        
    def on_cancel(self):
        self.result = False
        self.destroy()

class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("経理データ変換ツール")
        self.geometry("700x500")
        self.config = load_config()
        
        self.create_widgets()
        
    def create_widgets(self):
        # Instructions
        inst_frame = ttk.Frame(self, padding=10)
        inst_frame.pack(fill='x', padx=10)
        ttk.Label(inst_frame, text="手順:\n1. 弥生会計とInfomartのCSVファイルを選択してください。\n2. 「マスタ設定」で店舗や科目の紐付けを確認・修正してください。\n3. 「実行」ボタンを押して、Fooding Journal用CSVを作成します。", justify='left').pack(anchor='w')

        # File Selection Frame
        file_frame = ttk.LabelFrame(self, text="ファイル選択", padding=10)
        file_frame.pack(fill='x', padx=10, pady=5)
        
        # Yayoi File
        ttk.Label(file_frame, text="弥生会計データ (CSV):").grid(row=0, column=0, sticky='w')
        self.yayoi_path_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.yayoi_path_var, width=50).grid(row=0, column=1, padx=5)
        ttk.Button(file_frame, text="参照", command=lambda: self.browse_file(self.yayoi_path_var)).grid(row=0, column=2)
        
        # Infomart File
        ttk.Label(file_frame, text="Infomartデータ (CSV):").grid(row=1, column=0, sticky='w')
        self.infomart_path_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.infomart_path_var, width=50).grid(row=1, column=1, padx=5)
        ttk.Button(file_frame, text="参照", command=lambda: self.browse_file(self.infomart_path_var)).grid(row=1, column=2)
        
        # Action Frame
        action_frame = ttk.Frame(self, padding=10)
        action_frame.pack(fill='x', padx=10)
        
        ttk.Button(action_frame, text="マスタ設定", command=self.open_settings).pack(side='left')
        ttk.Button(action_frame, text="終了", command=self.destroy).pack(side='right', padx=5)
        ttk.Button(action_frame, text="実行", command=self.run_process).pack(side='right')
        
        # Log Frame
        log_frame = ttk.LabelFrame(self, text="処理ログ", padding=10)
        log_frame.pack(expand=True, fill='both', padx=10, pady=5)
        
        self.log_text = tk.Text(log_frame, state='disabled')
        self.log_text.pack(expand=True, fill='both')
        
    def browse_file(self, var):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if path:
            var.set(path)
            
    def log(self, message):
        self.log_text.config(state='normal')
        self.log_text.insert('end', message + "\n")
        self.log_text.see('end')
        self.log_text.config(state='disabled')
        self.update_idletasks()
        
    def open_settings(self):
        try:
            dlg = SettingsDialog(self, self.config)
            self.wait_window(dlg)
            self.log("設定画面を閉じました。")
        except Exception as e:
            import traceback
            err_msg = traceback.format_exc()
            messagebox.showerror("エラー", f"設定画面を開けませんでした:\n{e}")
            self.log(f"設定画面エラー: {err_msg}")

    def run_process(self):
        yayoi = self.yayoi_path_var.get()
        infomart = self.infomart_path_var.get()
        
        if not yayoi:
            messagebox.showerror("エラー", "弥生会計データを選択してください。")
            return
            
        if not infomart:
            messagebox.showerror("エラー", "Infomartデータを選択してください。")
            return
            
        self.log("処理を開始します...")
        try:
            # 1. Deduplicate
            deduplicated_rows, dup_count = deduplicate_data(yayoi, infomart)
            self.log(f"重複除外: {dup_count} 件")
            
            # 2. Aggregate
            aggregation = aggregate_data(deduplicated_rows, self.config)
            
            # 3. Generate Intermediate Report
            from datetime import datetime
            date_str = datetime.now().strftime("%Y%m%d")
            report_filename = f"yayoi-info{date_str}.csv"
            report_path = os.path.join(get_base_path(), report_filename)
            
            generate_report_csv(report_path, aggregation)
            self.log(f"集計結果レポートを作成しました: {report_path}")
            
            # 4. Show Confirmation Dialog
            dlg = ConfirmationDialog(self, aggregation, report_path)
            self.wait_window(dlg)
            
            if not dlg.result:
                self.log("処理を中止しました。")
                return
                
            # 5. Generate FJ File
            default_filename = datetime.now().strftime("accountFJ%y%m%d.csv")
            
            output_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
                initialfile=default_filename,
                title="Fooding Journal用CSVの保存先を指定してください"
            )
            if not output_path:
                self.log("キャンセルされました。")
                return

            fj_rows = generate_fj_rows(aggregation)
            write_fj_csv(output_path, fj_rows)
            
            self.log(f"Fooding Journal用CSVを出力しました: {output_path}")
            self.log(f"出力件数: {len(fj_rows)} 件")
            messagebox.showinfo("完了", "処理が完了しました。")
            
        except Exception as e:
            self.log(f"エラーが発生しました: {e}")
            messagebox.showerror("エラー", str(e))
