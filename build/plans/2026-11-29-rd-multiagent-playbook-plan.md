# R&D Multi-Agent Playbook Implementation Plan

**Goal:** Зібрати повний навчально-практичний R&D Playbook v1.0 (`PLAYBOOK.pdf`, `PLAYBOOK.md`, `README.md` та 25 робочих шаблонів у `templates/`) з автоматичною та візуальною перевіркою книжкової верстки.

**Architecture:** Модульний репозиторій у `/home/cyberdid/Projects/rd-multiagent-playbook`, де `templates/` містить готові до копіювання шаблони документів і промптів, `PLAYBOOK.md` фіксує повний еталонний текст українською мовою зі схемами Mermaid, `build/playbook.tex` реалізує книжкову верстку XeLaTeX із 5 векторними діаграмами TikZ і блоками `tcolorbox`, а `build/build_and_verify.py` перевіряє цілісність артефактів, компіляцію `tectonic` без помилок та рендерить сторінки у PNG для візуальної інспекції.

```mermaid
graph TD
    A["build/build_and_verify.py"] --> B["templates/ (18 документів + 7 промптів)"]
    A --> C["PLAYBOOK.md + README.md"]
    A --> D["build/playbook.tex"]
    D --> E["PLAYBOOK.pdf (Tectonic XeLaTeX)"]
    E --> F["build/preview_pages/*.png (pdftoppm)"]
```

**Tech Stack:** Markdown, XeLaTeX (`tectonic`), TikZ, `tcolorbox`, Python 3.12 (`build_and_verify.py`), `pdftoppm`, `pdfinfo`.

## Global Constraints
- Мова посібника та всіх шаблонів — українська; технічні терміни, маркери коду та шляхи файлів зберігають оригінальне написання.
- Жодних заповнювачів (`TBD`, `TODO`) ні в основному тексті, ні в шаблонах.
- Усі 25 файлів у `templates/` мають точно збігатися за шляхами зі згадками у `PLAYBOOK.md`, `README.md` та `PLAYBOOK.pdf`.
- Компіляція `tectonic`: код повернення `0`, відсутність невизначених посилань (`??`), відсутність `Overfull \hbox` понад `2.0 pt`.

---

### Task 1: Автоматичний валідатор пакета (`build/build_and_verify.py`)
- Перевіряє існування й непорожній обсяг усіх 25 шаблонів, `README.md`, `PLAYBOOK.md`.
- Перевіряє відсутність злитих назв файлів старого зразка (`PROJECTASSESSMENT.md`, `KNOWNISSUES.md`, `DECISIONLOG.md` тощо).
- Компілює `build/playbook.tex` через `/home/cyberdid/.local/bin/tectonic -X compile --keep-logs`, перевіряє `playbook.log` на `Undefined control sequence`, `Reference ... undefined`, `Citation ... undefined`, `Overfull \hbox` > `2.0pt`.
- Копіює скомпільований PDF у `PLAYBOOK.pdf` та рендерить сторінки через `pdftoppm -png -r 150`.

### Task 2: Шаблони документів проєкту (`templates/`, 18 файлів)
- `templates/AGENTS.md`
- `templates/docs/{PROJECT_ASSESSMENT,PROJECT_OVERVIEW,ARCHITECTURE,IMPLEMENTATION_STATUS,KNOWN_ISSUES}.md`
- `templates/planning/{ROADMAP,ARCHITECTURE_PLAN,DECISION_LOG,TASK_SPEC}.md`
- `templates/research/RESEARCH_QUESTIONS.md`, `templates/research/deep_research/REPORT_TEMPLATE.md`
- `templates/experiments/{EXPERIMENT_PLAN,RESULTS,EVALUATION}.md`
- `templates/reviews/{ARCHITECTURE_REVIEW,IMPLEMENTATION_REVIEW,EXPERIMENT_REVIEW}.md`

### Task 3: Бібліотека промптів по ролях (`templates/prompts/`, 7 файлів)
- `01_INVENTORY_AUDITOR.md` .. `07_CRITICAL_REVIEWER.md` з чіткими контрактами входу, обмеженнями, алгоритмом перевірки та форматом виходу.

### Task 4: Еталонний посібник `PLAYBOOK.md` та вхідна інструкція `README.md`
- Повні 4 частини (18 розділів + Додаток А зі шпаргалкою), 5 діаграм Mermaid, R&D Case Study, 10 антипатернів.

### Task 5: Книжкова верстка `build/playbook.tex` та візуальна верифікація `PLAYBOOK.pdf`
- Обкладинка, зміст, колонтитули, 4 стилі `tcolorbox`, 5 векторних діаграм `TikZ`, таблиці `tabularx`/`longtable`, повний текст усіх 18 розділів і односторінковий Cheat Sheet.
- Запуск `python3 build/build_and_verify.py`, посторінковий огляд PNG-рендерів, виправлення будь-яких оріхів верстки, фінальний `git commit`.
