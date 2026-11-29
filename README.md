# R&D Playbook: Методологія мультиагентної розробки та науково-технічних досліджень із використанням LLM

**Версія:** 1.0 | **Статус:** Навчально-практичний стандарт R&D-команди

Цей репозиторій містить повний робочий пакет для організації складних програмних, інженерних, системних та ML/AI-проєктів із використанням декількох великих мовних моделей (LLM), локальних агентів розробки та інструментів поглибленого дослідження (*Deep Research*).

---

## Склад пакета

| Файл / Директорія | Призначення |
|---|---|
| `PLAYBOOK.pdf` | Верстаний книжковий посібник (формат A4, діаграми процесів, таблиці, врізки правил, Stage Gates та односторінкова шпаргалка в кінці) — основний навчальний документ для читання та онбордингу. |
| `PLAYBOOK.md` | Повний еталонний текст посібника у форматі Markdown (зі схемами `Mermaid`) — зручно читати в Git, шукати через `rg` та підключати в контекст AI-агентів. |
| `templates/AGENTS.md` | Базовий файл правил репозиторію для автоматичного налаштування поведінки CLI- та IDE-агентів у вашому проєкті. |
| `templates/docs/` | Шаблони документації стану системи (`PROJECT_ASSESSMENT.md`, `PROJECT_OVERVIEW.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_STATUS.md`, `KNOWN_ISSUES.md`). |
| `templates/planning/` | Шаблони стратегічного та ітеративного планування (`ROADMAP.md`, `ARCHITECTURE_PLAN.md`, `DECISION_LOG.md`, `TASK_SPEC.md`). |
| `templates/research/` | Реєстр дослідницьких питань (`RESEARCH_QUESTIONS.md`) та шаблон звіту поглибленого дослідження з таблицею верифікації першоджерел (`deep_research/REPORT_TEMPLATE.md`). |
| `templates/experiments/` | Шаблони пререєстрації, фіксації та аналізу експериментів (`EXPERIMENT_PLAN.md`, `RESULTS.md`, `EVALUATION.md`). |
| `templates/reviews/` | Шаблони незалежного аудиту архітектури, коду та експериментів (`ARCHITECTURE_REVIEW.md`, `IMPLEMENTATION_REVIEW.md`, `EXPERIMENT_REVIEW.md`). |
| `templates/prompts/` | 7 готових до копіювання робочих промптів для кожної ролі методології (`01_INVENTORY_AUDITOR.md` .. `07_CRITICAL_REVIEWER.md`). |
| `build/` | Вихідний код книжкової верстки (`playbook.tex`) та скрипт автоматичної збірки й перевірки цілісності пакета (`build_and_verify.py`). |

---

## Швидкий старт за 5 хвилин

### Крок 1. Оберіть режим масштабування під вашу задачу

Не кожен проєкт потребує повного набору з 18 документів з першого дня. Оберіть контур відповідно до масштабу:

- **Режим Lite (5 файлів)** — для перевірки однієї R&D-гіпотези, прототипу або невеликого модуля тривалістю **до 1–2 тижнів**:
  ```bash
  mkdir -p my-rd-project/{docs,planning,experiments}
  cp templates/AGENTS.md my-rd-project/
  cp templates/docs/PROJECT_ASSESSMENT.md my-rd-project/docs/
  cp templates/docs/IMPLEMENTATION_STATUS.md my-rd-project/docs/
  cp templates/planning/ROADMAP.md my-rd-project/planning/
  cp templates/experiments/RESULTS.md my-rd-project/experiments/
  ```
- **Режим Full (повний каркас)** — для багатокомпонентних інженерних систем, тривалих науково-технічних досліджень, навчання моделей або командної роботи кількох виконавців:
  ```bash
  mkdir -p my-rd-project
  cp -r templates/{AGENTS.md,docs,planning,research,experiments,reviews} my-rd-project/
  ```

### Крок 2. Заповніть `docs/PROJECT_ASSESSMENT.md` власноруч

Перед першим зверненням до будь-якої моделі власник проєкту самостійно заповнює `docs/PROJECT_ASSESSMENT.md` (1–3 сторінки): яку проблему вирішуємо, що вже реально працює, а що є лише припущенням, і які маємо обмеження за часом та залізом.

### Крок 3. Рухайтеся за циклом Фаз I–VIII

1. **Якщо код уже є (Brownfield):** запустіть локального агента з промптом `templates/prompts/01_INVENTORY_AUDITOR.md` для read-only інвентаризації без переписування коду.
2. **Двомодельне планування:** подайте вхідні файли першій reasoning-моделі за `02_STRATEGIC_PLANNER.md`, а потім **окремо (без висновків першої!)** — другій моделі за `03_INDEPENDENT_CHALLENGER.md`. Зведіть результати у `planning/ROADMAP.md` та `planning/DECISION_LOG.md`.
3. **R&D-невідомі окремо від коду:** питання, де бракує перевіреного методу, винесіть у `research/RESEARCH_QUESTIONS.md` і опрацюйте через `04_DEEP_RESEARCH_BRIEF.md` з обов’язковою перевіркою реальності цитованих джерел.
4. **Аудит архітектури перед кодом:** перевірте цільовий план незалежною моделлю за `05_ARCHITECTURE_AUDITOR.md`.
5. **Ітеративна розробка та валідація:** ставте атомарні задачі через `planning/TASK_SPEC.md` (`06_IMPLEMENTATION_AGENT.md`) в окремих гілках / `git worktree` і перевіряйте реальний `git diff` та експерименти незалежним рецензентом за `07_CRITICAL_REVIEWER.md` (не більше 2 раундів рев’ю до рішення людини).

---

## Як перезібрати PDF-посібник та перевірити цілісність пакета

Для збірки використовується `tectonic` (XeLaTeX) та системні шрифти родини `Noto`:

```bash
python3 build/build_and_verify.py
```

Скрипт перевіряє наявність усіх 25 шаблонів, узгодженість посилань у `PLAYBOOK.md` та `build/playbook.tex`, компілює `PLAYBOOK.pdf`, аналізує лог верстки на відсутність помилок і виходу тексту за поля (`Overfull \hbox`) та генерує посторінкові PNG-прев’ю у `build/preview_pages/`.
