import libcst as cst
from typing import List, Dict
import re

AI_TAG = "# [AI-INSTRUMENTED]"
REFAC_TAG = "# [AI-INSTRUMENTED:refactored]"

# ----------------- Инструментирование -----------------
class LogInserter(cst.CSTTransformer):
    def __init__(self, suggestions: Dict):
        """
        suggestions = {func_name: {"level": "info", "msg_template": "..."}}
        """
        self.suggestions = suggestions

    def leave_FunctionDef(self, original_node, updated_node):
        func_name = original_node.name.value
        if func_name not in self.suggestions:
            return updated_node
        sugg = self.suggestions[func_name]
        log_stmt = cst.parse_statement(f'logger.{sugg["level"]}("{sugg["msg_template"]}") {AI_TAG}\n')
        new_body = [log_stmt] + list(updated_node.body.body)
        return updated_node.with_changes(body=updated_node.body.with_changes(body=new_body))

# ----------------- Рефакторинг -----------------
class LogRefactor(cst.CSTTransformer):
    def leave_Expr(self, original_node, updated_node):
        # Преобразуем print() в logger.info
        if isinstance(original_node.value, cst.Call) and getattr(original_node.value.func, "value", "") == "print":
            args = ", ".join([arg.code for arg in original_node.value.args])
            return cst.parse_statement(f'logger.info({args}) {REFAC_TAG}\n')
        return updated_node

    def leave_Call(self, original_node, updated_node):
        # Можно добавить нормализацию logger.* вызовов, если нужно
        return updated_node

# ----------------- Декораторы, async/await, генераторы, @property учитываются автоматически LibCST
def instrument_code(source: str, suggestions: Dict) -> str:
    module = cst.parse_module(source)
    module = module.visit(LogInserter(suggestions))
    return module.code

def refactor_logs(source: str) -> str:
    module = cst.parse_module(source)
    module = module.visit(LogRefactor())
    return module.code
