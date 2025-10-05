import os
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import libcst as cst
from agent_core import AI_TAG, instrument_code
from agent_llm import llm_assess_function
import jsonlines

SUGGESTIONS_FILE = ".agent_suggestions.json"
FINE_TUNING_FILE = "fine_tuning_dataset.jsonl"

class MultiFileLogGUI:
    def __init__(self, file_paths):
        self.file_paths = file_paths
        self.all_suggestions = {}
        self.user_edits = {}

        if os.path.exists(SUGGESTIONS_FILE):
            with open(SUGGESTIONS_FILE, "r", encoding="utf-8") as f:
                self.all_suggestions = json.load(f)

        self.root = tk.Tk()
        self.root.title("AI Logging Suggestions - Multi File")
        self.tab_control = ttk.Notebook(self.root)
        self.tabs = {}
        self.trees = {}
        self.setup_tabs()
        self.add_buttons()
        self.tab_control.pack(expand=1, fill="both")
        self.root.mainloop()

    def setup_tabs(self):
        for file_path in self.file_paths:
            tab = ttk.Frame(self.tab_control)
            self.tab_control.add(tab, text=os.path.basename(file_path))
            self.tabs[file_path] = tab
            tree = ttk.Treeview(tab, columns=("Level", "Message", "Rationale", "Status"), show="headings")
            tree.heading("Level", text="Level")
            tree.heading("Message", text="Message")
            tree.heading("Rationale", text="Rationale")
            tree.heading("Status", text="Status")
            tree.pack(fill=tk.BOTH, expand=True)
            self.trees[file_path] = tree

            # Если предложений нет, генерируем через LLM
            suggestions = self.all_suggestions.get(file_path, {})
            if not suggestions:
                with open(file_path, "r", encoding="utf-8") as f:
                    code = f.read()
                # Простейшее извлечение функций через CST
                module = cst.parse_module(code)
                for node in module.body:
                    if isinstance(node, cst.FunctionDef):
                        func_code = node.code
                        sugg = llm_assess_function(func_code, [])
                        suggestions[node.name.value] = sugg
                self.all_suggestions[file_path] = suggestions
                self.save_suggestions()

            for func_name, sugg in suggestions.items():
                tree.insert("", tk.END, iid=func_name, values=(
                    sugg["level"], sugg["msg_template"], "LLM suggestion", "Pending"
                ))

    def save_suggestions(self):
        with open(SUGGESTIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.all_suggestions, f, indent=2)

    # ----------------- GUI кнопки -----------------
    def add_buttons(self):
        frame = tk.Frame(self.root)
        frame.pack(fill=tk.X, pady=5)

        tk.Button(frame, text="Принять", command=self.accept_selected).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Отклонить", command=self.reject_selected).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Применить ко всем выбранным", command=self.apply_selected).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Закрыть", command=self.root.destroy).pack(side=tk.RIGHT, padx=5)

    def get_current_tree_and_file(self):
        tab_id = self.tab_control.select()
        for file_path, tab in self.tabs.items():
            if str(tab) == tab_id:
                return self.trees[file_path], file_path
        return None, None

    def edit_function(self, file_path, func_name):
        sugg = self.all_suggestions[file_path][func_name]
        edit_win = tk.Toplevel(self.root)
        edit_win.title(f"{file_path} - Редактирование {func_name}")

        tk.Label(edit_win, text="Level:").grid(row=0, column=0, sticky=tk.W)
        level_var = tk.StringVar(value=sugg["level"])
        tk.Entry(edit_win, textvariable=level_var).grid(row=0, column=1, sticky=tk.EW)

        tk.Label(edit_win, text="Message:").grid(row=1, column=0, sticky=tk.W)
        msg_var = tk.StringVar(value=sugg["msg_template"])
        tk.Entry(edit_win, textvariable=msg_var, width=80).grid(row=1, column=1, sticky=tk.EW)

        def save_edits():
            if file_path not in self.user_edits:
                self.user_edits[file_path] = {}
            self.user_edits[file_path][func_name] = {
                "level": level_var.get(),
                "msg_template": msg_var.get(),
                "status": "Pending"
            }
            tree = self.trees[file_path]
            tree.item(func_name, values=(level_var.get(), msg_var.get(), "Edited by user", "Pending"))
            edit_win.destroy()

        tk.Button(edit_win, text="Сохранить", command=save_edits).grid(row=2, column=1, sticky=tk.E)

    # ----------------- Принять / Отклонить -----------------
    def accept_selected(self):
        tree, file_path = self.get_current_tree_and_file()
        if not tree:
            return
        selected = tree.selection()
        for func_name in selected:
            self.edit_function(file_path, func_name)
            if file_path not in self.user_edits:
                self.user_edits[file_path] = {}
            if func_name not in self.user_edits[file_path]:
                self.user_edits[file_path][func_name] = self.all_suggestions[file_path][func_name]
            self.user_edits[file_path][func_name]["status"] = "Accepted"
            tree.set(func_name, "Status", "Accepted")

    def reject_selected(self):
        tree, file_path = self.get_current_tree_and_file()
        if not tree:
            return
        selected = tree.selection()
        for func_name in selected:
            if file_path not in self.user_edits:
                self.user_edits[file_path] = {}
            self.user_edits[file_path][func_name] = {"status": "Rejected"}
            tree.set(func_name, "Status", "Rejected")

    # ----------------- Применение и update fine-tuning -----------------
    def apply_selected(self):
        for file_path, edits in self.user_edits.items():
            accepted_funcs = [fn for fn, data in edits.items() if data.get("status") == "Accepted"]
            if not accepted_funcs:
                continue

            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()
            new_source = instrument_code(source, {fn: edits[fn] for fn in accepted_funcs})
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_source)

            # Обновляем таблицу
            tree = self.trees[file_path]
            for fn in accepted_funcs:
                tree.set(fn, "Status", "Applied")

            # ----------------- JSONL для fine-tuning -----------------
            with jsonlines.open(FINE_TUNING_FILE, mode='a') as writer:
                for fn in accepted_funcs:
                    writer.write({
                        "file": file_path,
                        "function_name": fn,
                        "agent_suggestion": edits[fn],
                        "human_final": edits[fn],
                    })

        messagebox.showinfo("Применение", "Принятые логи применены и dataset обновлён.")
        # Обновляем .agent_suggestions.json
        self.save_suggestions()
