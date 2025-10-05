from agent_gui import MultiFileLogGUI
from tkinter import filedialog

def run_passive_mode():
    file_paths = filedialog.askopenfilenames(title="Выберите Python файлы", filetypes=[("Python files", "*.py")])
    if file_paths:
        MultiFileLogGUI(file_paths)

def run_active_mode(file_paths):
    from agent_core import instrument_code
    from agent_llm import llm_assess_function
    import json, os

    for file_path in file_paths:
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
        # Генерация предложений через LLM
        import libcst as cst
        module = cst.parse_module(code)
        suggestions = {}
        for node in module.body:
            if isinstance(node, cst.FunctionDef):
                sugg = llm_assess_function(node.code, [])
                suggestions[node.name.value] = sugg
        new_code = instrument_code(code, suggestions)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_code)
        # Сохраняем предложения
        if os.path.exists(".agent_suggestions.json"):
            with open(".agent_suggestions.json", "r", encoding="utf-8") as f:
                all_suggestions = json.load(f)
        else:
            all_suggestions = {}
        all_suggestions[file_path] = suggestions
        with open(".agent_suggestions.json", "w", encoding="utf-8") as f:
            json.dump(all_suggestions, f, indent=2)
