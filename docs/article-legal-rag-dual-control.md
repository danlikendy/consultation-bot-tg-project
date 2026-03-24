УДК: 004.89
JEL: O33

Сергеев Степан Алексеевич
Старший преподаватель, Кафедра бизнес-информатики, Факультет информационных технологий и анализа больших данных
ORCID: 0009-0006-0606-8972, e-mail: stasergeev@fa.ru
Финансовый университет при Правительстве РФ, г. Москва, Россия

Марков Владислав Дмитриевич
Студент, Кафедра бизнес-информатики, Факультет информационных технологий и анализа больших данных
ORCID: 0009-0007-8604-1434, e-mail: 220673@edu.fa.ru
Финансовый университет при Правительстве РФ, г. Москва, Россия

Орлов Даниил Вадимович
Студент, Кафедра бизнес-информатики, Факультет информационных технологий и анализа больших данных
ORCID: 0009-0000-1937-7586, e-mail: 223497@edu.fa.ru
Финансовый университет при Правительстве РФ, г. Москва, Россия

Хуламханов Альберт Алимович
Студент, Кафедра бизнес-информатики, Факультет информационных технологий и анализа больших данных
ORCID: 0009-0004-2929-4265, e-mail: 223452@edu.fa.ru
Финансовый университет при Правительстве РФ, г. Москва, Россия

Цыганцов Артём Сергеевич
Студент, Кафедра бизнес-информатики, Факультет информационных технологий и анализа больших данных
ORCID: 0009-0009-1945-6802, e-mail: 220794@edu.fa.ru
Финансовый университет при Правительстве РФ, г. Москва, Россия

Доказательно ограниченная генерация и двухконтурный комплаенс в архитектуре юридического чат-бота

Аннотация
Юридически значимый ответ диалоговой системы нельзя свести к максимизации вероятности следующего токена: требуется явная связка вывода с проверяемыми источниками и заранее заданные границы допустимого поведения. Предлагается трактовать первичную юридическую консультацию в мессенджере как задачу согласования трёх ограничений — семантической полноты запроса, уровня правового риска и наличия ретривируемых фрагментов корпуса. Запрос формализуется кортежем (субъект права; объект или отрасль права; интенция; контекстные атрибуты), а политика безопасности описывается двумя контурами: прегенерационная маршрутизация (классификация риска, отказ, эскалация) и постгенерационные guardrails. Эмпирическая иллюстрация — открытый проект consultation-bot-tg (Telegram, Python, ChromaDB, эмбеддинги sentence-transformers, LLM через OpenAI/OpenRouter): RAG-пайплайн, конфигурируемые пороги риска в YAML, журналирование решений.

Ключевые слова
Юридический чат-бот, Retrieval-Augmented Generation, контур безопасности, классификация правового риска, эскалация, персональные данные, Telegram.

Для цитирования: Сергеев С.А., Марков В.Д., Орлов Д.В., Хуламханов А.А., Цыганцов А.С. Доказательно ограниченная генерация и двухконтурный комплаенс в архитектуре юридического чат-бота // Evidence-Bounded Generation and Dual-Loop Compliance in Legal Chatbot Architecture.

Sergeev Stepan Alekseevich
Senior Lecturer, Department of Business Informatics, Faculty of Information Technology and Big Data Analysis
ORCID: 0009-0006-0606-8972, e-mail: stasergeev@fa.ru
Financial University under the Government of the Russian Federation, Moscow, Russia

Markov Vladislav Dmitrievich
Student, Department of Business Informatics, Faculty of Information Technology and Big Data Analysis
ORCID: 0009-0007-8604-1434, e-mail: 220673@edu.fa.ru
Financial University under the Government of the Russian Federation, Moscow, Russia

Orlov Daniil Vadimovich
Student, Department of Business Informatics, Faculty of Information Technology and Big Data Analysis
ORCID: 0009-0000-1937-7586, e-mail: 223497@edu.fa.ru
Financial University under the Government of the Russian Federation, Moscow, Russia

Khulamkhanov Albert Alimovich
Student, Department of Business Informatics, Faculty of Information Technology and Big Data Analysis
ORCID: 0009-0004-2929-4265, e-mail: 223452@edu.fa.ru
Financial University under the Government of the Russian Federation, Moscow, Russia

Tsygantsov Artem Sergeevich
Student, Department of Business Informatics, Faculty of Information Technology and Big Data Analysis
ORCID: 0009-0009-1945-6802, e-mail: 220794@edu.fa.ru
Financial University under the Government of the Russian Federation, Moscow, Russia

Evidence-Bounded Generation and Dual-Loop Compliance in Legal Chatbot Architecture

Annotation
A legally consequential answer from a conversational system cannot be reduced to next-token probability maximisation alone: it requires an explicit link to verifiable sources and predefined bounds on admissible behaviour. Primary legal consultation in a messenger is framed as reconciling three constraints — semantic completeness of the request, the level of legal risk, and the availability of retrievable corpus fragments. The user turn is formalised as a tuple (subject of law; object or branch of law; intention; contextual attributes), while safety policy is split into two loops: pre-generation routing (risk classification, refusal, escalation) and post-generation guardrails. The empirical illustration is the open-source project consultation-bot-tg (Telegram, Python, ChromaDB, sentence-transformer embeddings, LLM via OpenAI/OpenRouter): a RAG pipeline, risk thresholds in YAML, and decision logging.

Keywords
Legal chatbot, Retrieval-Augmented Generation, safety layer, legal risk classification, escalation, personal data, Telegram.

For citation: Sergeev S.A., Markov V.D., Orlov D.V., Khulamkhanov A.A., Tsygantsov A.S. Evidence-Bounded Generation and Dual-Loop Compliance in Legal Chatbot Architecture.

ВВЕДЕНИЕ

Генеративные языковые модели в правовой коммуникации попадают в зазор между убедительностью формулировки и отсутствием гарантированной привязки к норме, факту и индивидуальной ситуации. Для практики это означает не столько «ошибку ответа», сколько распределение ответственности: кто именно отвечает за последствия рекомендации, если она оказалась неверной или неполной [1; 4; 5]. Инженерный вопрос формулируется так: какие инварианты должна соблюдать система до того, как пользователь увидит текст ответа.

Один из устойчивых ответов в NLP — Retrieval-Augmented Generation (RAG): генерация опирается на заранее отобранные фрагменты документов, что снижает степень «свободного полёта» модели относительно внутренних параметров [3]. Для юридического контура этого недостаточно: ретривал может вернуть шум, пользователь может сформулировать вопрос так, что любая норма будет интерпретирована вне адекватного контекста, а сама модель склонна к категоричности. В литературе по чат-ботам юридической помощи отдельно поднимаются вопросы конфиденциальности, статуса консультации и границ автоматизации [1; 7]. Ниже акцент переносится на архитектурную декомпозицию: как совместить RAG с явной политикой риска и постгенерационным контролем.

Объект анализа — референс-реализация consultation-bot-tg: Telegram-бот с корпусом текстовых источников, векторным поиском и модулем политики [10; 11]. Цель — описать устойчивую схему, пригодную для воспроизведения и аудита, а не рекламировать отдельный продукт.

1. ПОСТАНОВКА ЗАДАЧИ И ОГРАНИЧЕНИЯ

Обозначим через Q текст пользовательского запроса, через K — корпус документов, разбитый на фрагменты (чанки). Требуется построить процедуру, сопоставляющую паре (Q, K) итоговый ответ A при ограничениях:

— Доказательная опора: при активном требовании наличия источников генерация не выполняется, если релевантные чанки не найдены (принцип evidence-first) [10; 11].

— Риск-чувствительность: часть запросов переводится в режим эскалации к человеку-юристу без генерации «совета» [2; 4; 12].

— Постконтроль: даже при наличии контекста черновик проверяется на запрещённые обещания и при необходимости заменяется безопасным шаблоном [12].

Система оперирует не одной функцией потерь модели, а набором политик, заданных вне весов нейросети.

2. СЕМАНТИЧЕСКИЙ КОНТРАКТ ЗАПРОСА: КОРТЕЖ (S, O, I, C)

Чтобы снизить вариативность ответа и обосновать сценарии уточнения, запрос представляется структурированным кортежем: S (Subject) — субъект права; O (Object) — объект или отрасль; I (Intention) — цель обращения (информирование, расчёт, подготовка документа, оценочное суждение); C (Context) — атрибуты ситуации, подлежащие дозаполнению. Для фиксированных классов намерения I задаётся схема обязательных слотов: переход к генерации блокируется до заполнения минимально необходимого набора [1; 7]. Это согласуется с практикой slot-filling в диалоговых системах [8] и с идеей tool-augmented RAG, где решение о внешнем инструменте (поиск, калькулятор, шаблон) принимается после квалификации намерения [3; 11].

Таксономия запросов по степени опасности и структурной определённости включает: информационно-справочные; расчётно-аналитические; документные; стратегические. Последняя категория концентрирует максимальный риск подмены индивидуального юридического заключения [1; 7].

3. ДВУХКОНТУРНЫЙ КОМПЛАЕНС

Контур A (до генерации). На входе — нормализованный текст, признак наличия чанков после ретривала, конфигурация порогов. Классификатор риска относит запрос к уровням (в реализации — эвристика по ключевым словам с выносом правил в YAML, файл policy_overrides) [12]. Функция route_request в модуле src.policy.router выбирает стратегию: прямой ответ, ответ с оговорками, уточнение, отказ, эскалация. Высокий риск ведёт к эскалации; отсутствие источников при включённом флаге require_sources_for_advice — к отказу; верхняя граница риска для «простого» ответа задаётся параметром max_risk_for_direct_answer [11; 12].

Контур B (после генерации). Модуль src.policy.guardrails сканирует черновик на шаблоны категоричных гарантий; при срабатывании — подмена текста. Опционально добавляется дисклеймер. Решения и причины отказа фиксируются в src.policy.logging, что превращает эксплуатацию в источник эмпирических данных для настройки политики [11; 12].

Разделение контуров принципиально: контур A отвечает на вопрос «имеет ли смысл вообще генерировать», контур B — на вопрос «не нарушил ли черновик запреты, оставшиеся неявными в промпте».

4. RAG-КОНВЕЙЕР В CONSULTATION-BOT-TG

Канал доставки — Telegram Bot API [9]. Точка входа — функция handle_user_message в src.bot.handlers: нормализация строки, вызов Retriever, затем route_request, при допустимой стратегии — RAGPipeline.run и check_response [10; 11].

Ретривер (src.rag.retriever) строит эмбеддинг запроса (модель sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) и извлекает top-k ближайших фрагментов из ChromaDB (параметр top_k в конфигурации); размер чанка и перекрытие задаются при ингесте корпуса скриптом src.corpus.ingest [3; 11]. Корпус хранится как UTF-8-тексты в иерархии data/corpus/категория/источник.txt.

Генератор (src.rag.generator) получает системные инструкции: опора только на переданные фрагменты, указание источников, отказ от юридических гарантий, рекомендация обратиться к специалисту при пробелах [3; 4]. Пустой набор чанков при включённой политике источников обходит вызов LLM — возвращается шаблон отказа [10].

5. КАРТА ПРИМЕНИМОСТИ И ПЕРСОНАЛЬНЫЕ ДАННЫЕ

Карта применимости формализует три зоны: устойчивые сценарии (термины, процедуры, перечни документов при наличии корпуса); зона неопределённости (неполный контекст — уточнение и дисклеймер); обязательная эскалация (высокий риск, противоречивые источники, явный запрос на человека) [13]. Она служит мостом между кодом и организационными правилами внедрения.

Сбор атрибутов в компоненте контекста C (четвёртый элемент кортежа) через бот в общем случае попадает под 152-ФЗ: нужны правовое основание, прозрачность целей, политика конфиденциальности, минимизация объёма данных, ограничение сроков хранения; при необходимости — уведомительный режим в отношении Роскомнадзора [6]. Эти требования накладываются на проектирование логов и хранения сессий независимо от качества RAG [1].

ВЫВОДЫ

1. Для юридического первого контура целесообразна явная модель «запрос как кортеж (S, O, I, C) + политика слотов»: она связывает NLP-компоненты с требованиями к полноте контекста.

2. RAG задаёт верхнюю границу галлюцинаций по отношению к корпусу, но не снимает обязанность раздельного контроля до и после генерации; двухконтурная схема даёт проверяемые точки аудита.

3. Реализация consultation-bot-tg демонстрирует, что пороги риска и триггеры комплаенса могут выноситься в конфигурацию, а решения системы — журналироваться, что критично для итеративной доработки политики [10; 11; 12].

ЗАКЛЮЧЕНИЕ

Предложенная архитектурная рамка не отменяет роли юриста; она задаёт интерфейс, в котором автоматизация возможна там, где риск управляем, контекст восполним, а источники проверяемы. Практический выигрыш — в повторяемости: новый корпус, новые YAML-правила и анализ логов меняют поведение системы без переписывания ядра. Ограничения остаются фундаментальными: стратегические запросы, дефицит фактов, конфликт норм и персональные последствия требуют эскалации независимо от размера модели.

Список литературы

1. Давранов Д., Равшанова Б., Бурхонова А., Бахриддинова Р. Правовые аспекты использования чат-ботов в юридическом консультировании // Modern Science and Research. – 2025. – Т. 4, № 4. – С. 836–845.
2. Зубарев С. М., Калмыкова А. В. Использование технологий искусственного интеллекта в правоприменительной деятельности: риски и перспективы // Lex Russica. – 2022. – Т. 75, № 3. – С. 116–126.
3. Lewis P., Perez E., Piktus A. et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks // Advances in Neural Information Processing Systems. – 2020. – Vol. 33. – P. 9459–9474.
4. Минбалеев А. В., Сергеев А. Ю. Правовые риски использования технологий искусственного интеллекта в юридической деятельности // Вестник Южно-Уральского государственного университета. Серия: Право. – 2021. – Т. 21, № 4. – С. 98–103.
5. Сидоренко Е. Л. Искусственный интеллект и «цифровые» профессии в праве: новые вызовы // Журнал российского права. – 2021. – № 11. – С. 5–17.
6. Федеральный закон РФ от 27 июля 2006 г. № 152-ФЗ «О персональных данных» // Справочно-правовая система «КонсультантПлюс». – URL: https://www.consultant.ru/document/cons_doc_LAW_61801/ (дата обращения: 18.03.2025).
7. Чуприн А. С. Разработка чат-бота юридической помощи: магистерская диссертация. – М.: НИУ ВШЭ, 2025.
8. Jurafsky D., Martin J. H. Speech and Language Processing. 3rd ed. Draft. Stanford University, 2023. – URL: https://web.stanford.edu/~jurafsky/slp3/ (дата обращения: 18.03.2025).
9. Telegram Bot API. – URL: https://core.telegram.org/bots/api (дата обращения: 18.03.2025).
10. Юридический чат-бот (consultation-bot-tg): репозиторий проекта. – URL: https://github.com/danlikendy/consultation-bot-tg-project (дата обращения: 18.03.2025).
11. Референс-архитектура юридического чат-бота // consultation-bot-tg-project. – URL: https://github.com/danlikendy/consultation-bot-tg-project/blob/main/docs/architecture.md (дата обращения: 18.03.2025).
12. Policy безопасности юридического чат-бота // consultation-bot-tg-project. – URL: https://github.com/danlikendy/consultation-bot-tg-project/blob/main/docs/policy.md (дата обращения: 18.03.2025).
13. Карта применимости v1 // consultation-bot-tg-project. – URL: https://github.com/danlikendy/consultation-bot-tg-project/blob/main/docs/applicability-map.md (дата обращения: 18.03.2025).

References

1. Davranov D., Ravshanova B., Burkhonova A., Bakhriddinova R. Legal Aspects of Using Chatbots in Legal Consulting // Modern Science and Research. – 2025. – Vol. 4, No. 4. – Pp. 836–845.
2. Zubarev S. M., Kalmykova A. V. The Use of Artificial Intelligence Technologies in Law Enforcement Activity: Risks and Prospects // Lex Russica. – 2022. – Vol. 75, No. 3. – Pp. 116–126.
3. Lewis P., Perez E., Piktus A. et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks // Advances in Neural Information Processing Systems. – 2020. – Vol. 33. – Pp. 9459–9474.
4. Minbaleev A. V., Sergeev A. Yu. Legal Risks of Using Artificial Intelligence Technologies in Legal Activity // Bulletin of South Ural State University. Series: Law. – 2021. – Vol. 21, No. 4. – Pp. 98–103.
5. Sidorenko E. L. Artificial Intelligence and Digital Professions in Law: New Challenges // Journal of Russian Law. – 2021. – No. 11. – Pp. 5–17.
6. Federal Law of the Russian Federation of July 27, 2006 No. 152-FZ On Personal Data // ConsultantPlus Legal Reference System. – URL: https://www.consultant.ru/document/cons_doc_LAW_61801/ (date of access: 18.03.2025).
7. Chuprin A. S. Development of a Legal Assistance Chatbot: Master's Thesis. – Moscow: HSE University, 2025.
8. Jurafsky D., Martin J. H. Speech and Language Processing. 3rd ed. Draft. Stanford University, 2023. – URL: https://web.stanford.edu/~jurafsky/slp3/ (date of access: 18.03.2025).
9. Telegram Bot API. – URL: https://core.telegram.org/bots/api (date of access: 18.03.2025).
10. Legal Chatbot (consultation-bot-tg): Project Repository. – URL: https://github.com/danlikendy/consultation-bot-tg-project (date of access: 18.03.2025).
11. Reference Architecture of a Legal Chatbot // consultation-bot-tg-project. – URL: https://github.com/danlikendy/consultation-bot-tg-project/blob/main/docs/architecture.md (date of access: 18.03.2025).
12. Security Policy of the Legal Chatbot // consultation-bot-tg-project. – URL: https://github.com/danlikendy/consultation-bot-tg-project/blob/main/docs/policy.md (date of access: 18.03.2025).
13. Applicability Map v1 // consultation-bot-tg-project. – URL: https://github.com/danlikendy/consultation-bot-tg-project/blob/main/docs/applicability-map.md (date of access: 18.03.2025).
