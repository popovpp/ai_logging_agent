# AI Logging Agent

## Установка

```bash
git clone <repo-url>
cd ai_logging_agent
pip install -r requirements.txt
export OPENAI_API_KEY=<your_key>


Режимы работы
Passive (GUI)
`from agent_pipeline import run_passive_mode
run_passive_mode()`


Multi-file workflow

Редактирование предложений

Принятие / отклонение / применение

Авто-обновление fine-tuning JSONL

Active (CLI)
`from agent_pipeline import run_active_mode
run_active_mode(["example.py"])`


Прямое внесение логов через LLM

Поддержка async/await, генераторов, декораторов, @property

Дополнительно

Рефакторинг существующих логов (logger.*, print())

Метки # [AI-INSTRUMENTED] и # [AI-INSTRUMENTED:refactored]

Кеширование LLM и rate-limiting

Автоматический сбор данных для fine-tuning: .agent_suggestions.json и fine_tuning_dataset.jsonl


---

Заключение 

- Поддерживает **инструментирование и рефакторинг кода** через LibCST.  
- Работает с **LLM для выбора уровня логирования и шаблонов сообщений**.  
- Имеет **GUI multi-file workflow с редактированием, принятием/отклонением и применением**.  
- **Автоматически обновляет JSONL датасет** для fine-tuning.  
- Поддерживает **Passive и Active режимы**.  

---
