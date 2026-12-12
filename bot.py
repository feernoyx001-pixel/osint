import os, re, io, json, html, codecs, asyncio, threading, hashlib, base64, ipaddress
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from math import radians, degrees, sin, cos, asin, sqrt, atan2, atan
from urllib.parse import quote_plus, quote, unquote
from http.server import BaseHTTPRequestHandler, HTTPServer
import httpx
from PIL import Image
from telegram import Update, BotCommand, InlineKeyboardButton as B, InlineKeyboardMarkup as M
from telegram.error import BadRequest
from telegram.ext import (Application, CommandHandler,
    CallbackQueryHandler, MessageHandler, ContextTypes, filters)

# ================= ДАННЫЕ =================
TOPICS = {
 "osint": "🔎 OSINT\nСбор информации из открытых источников. Всегда проверяй источник дважды.\n\nВыбери инструмент:",
 "geoint": "🌍 GEOINT\nГеолокация и анализ места. Координаты можно просто прислать в чат.\n\nВыбери инструмент:",
 "humint": "🧠 HUMINT\nИнформация от людей: интервью, оценка источников. Этика и согласие обязательны.\n\nВыбери раздел:",
 "method": "📚 Методология\nЧек-листы, шаблоны и правила работы.",
 "utils": "🧮 Утилиты\nКодирование, хэши, извлечение данных из текста. Выбери инструмент и отправь текст.",
 "notes": "📝 Журнал расследования\nЗаметки с отметкой времени (UTC).\n"
   "На бесплатном Render заметки хранятся до перезапуска сервиса, поэтому важное экспортируй в файл.",
 "res": "🌐 Ресурсы и сайты\nВыбери категорию. Или найди нужное через поиск.",
 "learn": "🎓 Обучение\nГде и как учиться OSINT и геолокации.",
 "geocheck": "✅ Чек-лист геолокации\n\n"
   "1. Язык и алфавит вывесок\n2. Сторона движения, разметка, знаки\n"
   "3. Номера и цвета авто\n4. Тип застройки и архитектура\n"
   "5. Растительность и рельеф\n6. Тени → время и направление (/shadow, /sun)\n"
   "7. Погода на фото → сверь с /wx\n8. Уникальные объекты → поиск в OSM/Overpass\n"
   "9. Сверка со спутником и панорамами\n10. Подтверди минимум 2 независимыми признаками",
 "imgcheck": "🖼 Проверка фото\n\n"
   "1. Обратный поиск (/rev)\n2. EXIF: отправь снимок как файл\n"
   "3. Ищи первоисточник и самую раннюю публикацию\n"
   "4. Сверь погоду (/wx), тени и время (/sun)\n5. Сверь детали с картой и панорамами\n"
   "6. Сохрани копию страницы (/archive)\n"
   "7. Помни про монтаж и генерацию: ищи артефакты, странный текст, неправильные детали",
 "vidcheck": "🎬 Проверка видео\n\n"
   "1. Ключевые кадры → обратный поиск (InVID)\n2. Найди первую публикацию и автора\n"
   "3. Сверь тени, погоду, время суток\n4. Ориентиры → геолокация\n"
   "5. Звук: язык, акценты, фоновые шумы\n6. Признаки монтажа и дипфейка\n"
   "7. Сохрани копию и метаданные",
 "cycle": "🧭 Цикл расследования\n\n"
   "1. Чёткий вопрос\n2. План: какие источники и методы\n3. Сбор данных с архивацией\n"
   "4. Обработка и сверка источников\n5. Анализ и оценка достоверности\n"
   "6. Отчёт и уровень уверенности\n7. Новые вопросы → снова к пункту 1",
 "opsec": "🛡 Безопасность исследователя\n\n"
   "• Отдельный браузер или профиль для работы\n• Не входи в личные аккаунты\n"
   "• Не взаимодействуй с объектами исследования\n"
   "• Сохраняй доказательства: архивные копии, скриншоты с датой, хэши файлов (/hash)\n"
   "• Не открывай подозрительные файлы на основном устройстве\n• Соблюдай закон и правила платформ",
 "interview": "🎤 Интервью: чек-лист\n\n"
   "• Получи согласие и объясни цель\n• Готовь открытые вопросы\n• Отделяй факты от оценок\n"
   "• Уточняй: человек видел сам или слышал от других\n• Фиксируй дату, время, место\n"
   "• Не раскрывай источник без его согласия\n• Перепроверяй независимо",
 "source": "📊 Оценка источника (шкала Admiralty)\n\n"
   "Надёжность источника:\nA — полностью надёжен\nB — обычно надёжен\n"
   "C — довольно надёжен\nD — обычно ненадёжен\nE — ненадёжен\nF — оценить нельзя\n\n"
   "Достоверность информации:\n1 — подтверждена\n2 — вероятно верна\n"
   "3 — возможно верна\n4 — сомнительна\n5 — маловероятна\n6 — оценить нельзя",
 "report": "📝 Шаблон отчёта\n\n"
   "1. Вопрос/задача\n2. Источники (ссылки + архивные копии)\n"
   "3. Факты (что подтверждено)\n4. Оценка достоверности (A1–F6)\n"
   "5. Выводы и уровень уверенности\n6. Пробелы и что проверить дальше\n"
   "7. Дата, время (UTC), автор",
 "train": "🎯 План тренировки на неделю\n\n"
   "Пн: задача на геолокацию (GeoGuessr или Quiztime)\nВт: разбор кейса Bellingcat\n"
   "Ср: практика Overpass Turbo\nЧт: проверка фото по чек-листу\n"
   "Пт: мини-отчёт по шаблону\nСб: разбор ошибок\nВс: отдых",
 "exif": "🖼 EXIF фото\n\nОтправь снимок как файл: скрепка → Файл (не «Фото»). "
   "Бот покажет камеру, дату съёмки и GPS, если они есть.\nTelegram удаляет метаданные из обычных фото.",
 "cmds": "📟 Команды\n\n"
   "Поиск: /find /gloss /wiki\nГео: /coords /geocode /dist /dest /shadow /sun /wx /time /ts\n"
   "Сеть: /dork /domain /subs /ip /rev /archive\n"
   "Утилиты: /hash /b64 /unb64 /rot13 /hex /unhex /urlenc /urldec /defang /refang /extract\n"
   "Заметки: /note /notes /delnote /clearnotes\n/menu — меню",
 "ethics": "⚖️ Этика\nТолько законный сбор открытых данных. "
   "Не используй для слежки, травли и доксинга. Уважай приватность людей.",
}

RCATS = [("gen", "🔎 Общее OSINT"), ("geo", "🌍 Карты и спутники"), ("img", "🖼 Фото и видео"),
         ("web", "🌐 Домены и сети"), ("trans", "✈️ Транспорт"), ("fact", "📰 Факт-чекинг"),
         ("corp", "🏢 Компании и документы"), ("learn", "🎓 Обучение")]

# (категория, название, ссылка, описание, теги для поиска)
RES = [
 ("gen", "OSINT Framework", "https://osintframework.com", "каталог инструментов по категориям", "каталог framework инструменты tools"),
 ("gen", "Bellingcat Toolkit", "https://bellingcat.gitbook.io/toolkit", "набор инструментов для расследований", "беллингкэт toolkit расследования"),
 ("gen", "Awesome OSINT", "https://github.com/jivoi/awesome-osint", "большой список ресурсов на GitHub", "список github awesome"),
 ("gen", "Google Hacking Database", "https://www.exploit-db.com/google-hacking-database", "база поисковых запросов (dorks)", "dork дорки google поиск"),
 ("gen", "Wikidata", "https://www.wikidata.org", "структурированные данные о людях, местах, организациях", "викидата база данных wiki"),
 ("gen", "Wayback Machine", "https://web.archive.org", "архив веб-страниц", "архив wayback страницы история"),
 ("gen", "archive.today", "https://archive.ph", "быстрые снимки страниц", "архив снимок страницы"),
 ("geo", "OpenStreetMap", "https://www.openstreetmap.org", "открытая карта мира", "карта osm map"),
 ("geo", "Overpass Turbo", "https://overpass-turbo.eu", "поиск объектов по тегам OSM", "overpass объекты поиск запросы osm"),
 ("geo", "Google Earth", "https://earth.google.com/web/", "спутниковые снимки и история", "спутник снимки earth история"),
 ("geo", "Copernicus Browser", "https://browser.dataspace.copernicus.eu", "снимки Sentinel", "sentinel спутник снимки copernicus"),
 ("geo", "Sentinel Hub EO Browser", "https://apps.sentinel-hub.com/eo-browser/", "анализ спутниковых снимков", "sentinel спутник снимки eo"),
 ("geo", "NASA Worldview", "https://worldview.earthdata.nasa.gov", "ежедневные снимки Земли", "nasa спутник снимки"),
 ("geo", "NASA FIRMS", "https://firms.modaps.eosdis.nasa.gov/map/", "карта пожаров и термоточек", "пожар огонь fire термоаномалии"),
 ("geo", "USGS EarthExplorer", "https://earthexplorer.usgs.gov", "архив снимков Landsat и др.", "landsat снимки архив usgs"),
 ("geo", "Mapillary", "https://www.mapillary.com/app", "уличные фото от пользователей", "улицы фото панорамы street"),
 ("geo", "Wikimapia", "https://wikimapia.org", "карта с описаниями объектов", "объекты описания карта"),
 ("geo", "SunCalc", "https://www.suncalc.org", "положение Солнца и тени", "солнце тень время sun shadow"),
 ("geo", "PeakVisor", "https://peakvisor.com", "определение гор и вершин", "горы вершины рельеф"),
 ("geo", "Zoom Earth", "https://zoom.earth", "свежие спутниковые снимки и погода", "спутник погода живые"),
 ("geo", "Windy", "https://www.windy.com", "погода, ветер, облачность", "погода ветер облака weather"),
 ("geo", "OpenInfraMap", "https://openinframap.org", "энергосети и инфраструктура", "электросети линии инфраструктура"),
 ("geo", "OpenRailwayMap", "https://www.openrailwaymap.org", "железные дороги мира", "железная дорога поезда rail"),
 ("geo", "OpenSeaMap", "https://map.openseamap.org", "морская карта", "море порты маяки sea"),
 ("geo", "Яндекс Карты", "https://yandex.com/maps", "карты и панорамы (СНГ)", "карты панорамы россия снг"),
 ("geo", "2GIS", "https://2gis.com", "подробные карты городов", "карты города организации"),
 ("img", "InVID-WeVerify", "https://www.invid-project.eu/tools-and-services/invid-verification-plugin/", "плагин для проверки видео и фото", "видео ключевые кадры проверка плагин"),
 ("img", "TinEye", "https://tineye.com", "обратный поиск по картинке", "обратный поиск картинка reverse"),
 ("img", "Google Lens", "https://lens.google.com", "поиск по изображению", "обратный поиск картинка lens"),
 ("img", "Yandex Images", "https://yandex.com/images/", "сильный поиск по местам и объектам на фото", "обратный поиск картинка яндекс"),
 ("img", "Bing Visual Search", "https://www.bing.com/visualsearch", "визуальный поиск", "обратный поиск картинка bing"),
 ("img", "FotoForensics", "https://fotoforensics.com", "анализ ошибок сжатия (ELA)", "монтаж подделка ela анализ"),
 ("img", "Forensically", "https://29a.ch/photo-forensics/", "набор инструментов для анализа фото", "монтаж подделка анализ метаданные"),
 ("img", "Jeffrey's Image Metadata Viewer", "http://exif.regex.info/exif.cgi", "просмотр EXIF онлайн", "exif метаданные"),
 ("web", "crt.sh", "https://crt.sh", "журнал сертификатов, поддомены", "сертификаты поддомены ssl"),
 ("web", "urlscan.io", "https://urlscan.io", "сканирование и история сайтов", "сайт скан url"),
 ("web", "VirusTotal", "https://www.virustotal.com", "проверка файлов, доменов, IP", "вирус репутация домен ip файл"),
 ("web", "Shodan", "https://www.shodan.io", "поисковик по устройствам в сети", "устройства порты сервисы iot"),
 ("web", "Censys", "https://search.censys.io", "поиск по хостам и сертификатам", "хосты сертификаты порты"),
 ("web", "DNSDumpster", "https://dnsdumpster.com", "карта DNS-записей домена", "dns домен записи"),
 ("web", "ICANN Lookup", "https://lookup.icann.org", "официальный RDAP/whois", "whois rdap домен"),
 ("web", "ViewDNS.info", "https://viewdns.info", "набор DNS-инструментов", "dns домен ip история"),
 ("web", "BuiltWith", "https://builtwith.com", "технологии сайта", "технологии cms сайт стек"),
 ("web", "SecurityTrails", "https://securitytrails.com", "история DNS и поддомены", "dns история поддомены"),
 ("web", "Hurricane Electric BGP", "https://bgp.he.net", "сети, ASN, префиксы", "bgp asn сеть префиксы провайдер"),
 ("trans", "Flightradar24", "https://www.flightradar24.com", "самолёты в реальном времени", "самолёты рейсы авиа flights aircraft"),
 ("trans", "ADS-B Exchange", "https://globe.adsbexchange.com", "самолёты без фильтрации", "самолёты adsb авиа"),
 ("trans", "FlightAware", "https://flightaware.com", "рейсы и история полётов", "рейсы история авиа"),
 ("trans", "Planespotters", "https://www.planespotters.net", "база бортов и фото самолётов", "борт самолёт регистрация"),
 ("trans", "MarineTraffic", "https://www.marinetraffic.com", "суда в реальном времени", "суда корабли порты vessels ships"),
 ("trans", "VesselFinder", "https://www.vesselfinder.com", "поиск судов и портов", "суда корабли ais"),
 ("fact", "Google Fact Check Explorer", "https://toolbox.google.com/factcheck/explorer", "поиск по проверкам фактов", "факт проверка fake фейк"),
 ("fact", "Snopes", "https://www.snopes.com", "разбор слухов и фейков", "фейк слухи проверка"),
 ("fact", "Reuters Fact Check", "https://www.reuters.com/fact-check/", "проверки от Reuters", "фейк проверка новости"),
 ("fact", "AFP Fact Check", "https://factcheck.afp.com", "проверки от AFP", "фейк проверка новости"),
 ("fact", "StopFake", "https://www.stopfake.org", "разбор дезинформации", "фейк дезинформация проверка"),
 ("fact", "EUvsDisinfo", "https://euvsdisinfo.eu", "база дезинформационных кейсов", "дезинформация пропаганда"),
 ("fact", "Bellingcat", "https://www.bellingcat.com", "расследования и методики", "расследования методики кейсы"),
 ("corp", "OpenCorporates", "https://opencorporates.com", "реестр компаний мира", "компании реестр юрлица бизнес"),
 ("corp", "OCCRP Aleph", "https://aleph.occrp.org", "документы и данные расследований", "документы данные утечки расследования"),
 ("corp", "DocumentCloud", "https://www.documentcloud.org", "публичные документы журналистов", "документы журналистика pdf"),
 ("corp", "SEC EDGAR", "https://www.sec.gov/edgar/search/", "отчётность компаний США", "отчёты компании сша sec финансы"),
 ("learn", "Bellingcat Guides", "https://www.bellingcat.com/resources/", "руководства и кейсы", "обучение гайды уроки"),
 ("learn", "OSINT Curious", "https://osintcurio.us", "блог, видео и подкаст", "обучение блог видео"),
 ("learn", "Week in OSINT", "https://sector035.nl", "еженедельная подборка новостей OSINT", "новости подборка неделя"),
 ("learn", "Trace Labs", "https://www.tracelabs.org", "OSINT-соревнования для поиска пропавших", "ctf соревнования практика"),
 ("learn", "GeoGuessr", "https://www.geoguessr.com", "тренировка геолокации в игре", "тренировка геолокация игра"),
 ("learn", "OSINT Dojo", "https://www.osintdojo.com", "бесплатные уроки и ресурсы", "обучение курс уроки"),
 ("learn", "OSINT Combine", "https://www.osintcombine.com", "обучение и инструменты", "обучение курс инструменты"),
]

GLOSS = {
 "OSINT": "Разведка по открытым источникам: СМИ, соцсети, реестры, карты, снимки.",
 "GEOINT": "Геопространственная разведка: анализ карт, снимков и местности.",
 "HUMINT": "Информация, полученная от людей: интервью, опросы, наблюдатели.",
 "SIGINT": "Разведка по перехвату сигналов и связи. Не про открытые источники.",
 "IMINT": "Анализ изображений: фото, видео, спутниковые снимки.",
 "SOCMINT": "Анализ открытых данных соцсетей на уровне событий и групп.",
 "FININT": "Анализ финансовых данных: компании, отчётность, сделки.",
 "Геолокация": "Определение места, где сделан снимок или видео.",
 "Хронолокация": "Определение времени съёмки по теням, погоде и другим признакам.",
 "EXIF": "Метаданные фото: камера, дата, иногда GPS.",
 "IOC": "Индикатор компрометации: IP, домен, хэш файла и подобные признаки.",
 "Dork": "Специальный поисковый запрос с операторами (site:, filetype: и др.).",
 "WHOIS/RDAP": "Реестровые данные о домене или IP: регистратор, даты, сеть.",
 "Certificate Transparency": "Публичные журналы выданных сертификатов, по ним находят поддомены.",
 "OPSEC": "Безопасность работы: как не оставлять лишних следов и не подставляться.",
 "Дипфейк": "Синтетическое видео или аудио, созданное нейросетью.",
 "Admiralty": "Шкала оценки: надёжность источника (A–F) и достоверность данных (1–6).",
 "Пассивная разведка": "Сбор данных без прямого контакта с объектом.",
 "Defang": "Обезвреживание ссылок (hxxp, [.]), чтобы их нельзя было открыть случайно.",
}

TOOLS_IDX = [
 ("coords", "Конвертер координат DMS и десятичных", "координаты широта долгота gps dms convert"),
 ("geocode", "Название места → координаты", "адрес геокодинг поиск места address"),
 ("dist", "Расстояние и азимут между точками", "расстояние distance bearing азимут"),
 ("dest", "Точка по азимуту и расстоянию", "направление destination"),
 ("shadow", "Высота Солнца по длине тени", "тень солнце высота sun elevation"),
 ("sun", "Восход, закат, солнечный полдень", "восход закат sunrise sunset полдень"),
 ("wx", "Погода в прошлом по месту и дате", "погода weather история дождь облачность"),
 ("time", "Часовые пояса и перевод в UTC", "время timezone utc"),
 ("ts", "Unix-время в дату", "unix timestamp время"),
 ("dork", "Поисковые запросы для домена", "dork google поиск site filetype"),
 ("domain", "RDAP, DNS и ссылки по домену", "whois dns домен регистратор"),
 ("subs", "Поддомены из сертификатов", "поддомены subdomains crt сертификаты"),
 ("ip", "IP: сеть по реестру и ссылки", "ip адрес сеть rdap"),
 ("rev", "Обратный поиск по картинке", "фото картинка reverse image lens tineye"),
 ("archive", "Копии страницы в веб-архиве", "архив wayback сохранить страницу"),
 ("wiki", "Поиск по Википедии", "википедия справка wikipedia"),
 ("gloss", "Глоссарий терминов", "термин определение словарь"),
 ("extract", "Достать ссылки, IP, домены, хэши из текста", "извлечь ссылки ioc текст"),
 ("defang", "Безопасный вид ссылок (hxxp)", "ссылки обезвредить defang"),
 ("hash", "MD5, SHA1, SHA256 текста", "хэш hash md5 sha"),
 ("note", "Журнал заметок", "заметки журнал записать"),
]

PROMPTS = {
 "dork": "Отправь домен, например: example.com",
 "domain": "Отправь домен, например: example.com",
 "subs": "Отправь домен, например: example.com (поиск может занять до 30 секунд)",
 "ip": "Отправь публичный IP, например: 8.8.8.8",
 "rev": "Отправь прямую ссылку на картинку (https://...jpg)",
 "archive": "Отправь ссылку на страницу (https://...)",
 "wiki": "Отправь запрос для поиска в Википедии",
 "find": "Отправь слово или фразу. Найду ресурсы, термины и команды бота, а также дам ссылки для поиска в сети.",
 "gloss": "Отправь термин (например: OSINT) или слово «список»",
 "coords": "Отправь координаты:\n48.8584, 2.2945\nили 48°51'30\"N 2°17'40\"E",
 "geocode": "Отправь название места или адрес, например: Эйфелева башня Париж",
 "dist": "Отправь 4 числа: lat1 lon1 lat2 lon2\nПример: 48.8584 2.2945 51.5007 -0.1246",
 "dest": "Отправь: lat lon азимут км\nПример: 48.8584 2.2945 90 10",
 "shadow": "Отправь: высота_объекта длина_тени (в одних единицах)\nПример: 1.8 2.5",
 "sun": "Отправь: lat lon [дата]\nПример: 48.8584 2.2945 2024-05-01",
 "wx": "Отправь: lat lon дата [час UTC]\nПример: 48.8584 2.2945 2024-05-01 14",
 "time": "Отправь зону или зону + дату:\nEurope/Moscow\nAsia/Tashkent 2024-05-01 14:30",
 "ts": "Отправь unix-время, например: 1700000000",
 "hash": "Отправь текст для хэширования",
 "b64": "Отправь текст для кодирования в base64",
 "unb64": "Отправь строку base64",
 "rot13": "Отправь текст для ROT13",
 "hex": "Отправь текст для перевода в hex",
 "unhex": "Отправь hex-строку",
 "urlenc": "Отправь текст для URL-кодирования",
 "urldec": "Отправь URL-кодированную строку",
 "defang": "Отправь текст со ссылками. Заменю на безопасный вид (hxxp, [.])",
 "refang": "Отправь обезвреженный текст, верну обычные ссылки",
 "extract": "Отправь текст. Достану ссылки, IP-адреса, домены и хэши",
 "note": "Отправь текст заметки",
 "delnote": "Отправь номер заметки, например: 2",
}

CATS = {
 "osint": [("🔍 Dorks", "t:dork"), ("🌐 Домен", "t:domain"), ("🧬 Поддомены", "t:subs"),
           ("🛰 IP", "t:ip"), ("🔁 Поиск по фото", "t:rev"), ("🗄 Архив страницы", "t:archive"),
           ("📖 Википедия", "t:wiki"), ("📰 Факт-чекинг", "r:fact")],
 "geoint": [("📍 Координаты", "t:coords"), ("🗺 Место → координаты", "t:geocode"),
            ("📏 Расстояние", "t:dist"), ("🧭 Точка по азимуту", "t:dest"),
            ("☀️ Тень → Солнце", "t:shadow"), ("🌅 Восход/закат", "t:sun"),
            ("🌦 Погода в прошлом", "t:wx"), ("🕒 Время и пояса", "t:time"),
            ("🖼 EXIF фото", "p:exif"), ("🌐 Карты и спутники", "r:geo"),
            ("✅ Чек-лист", "p:geocheck")],
 "humint": [("📊 Оценка источника", "p:source"), ("🎤 Интервью", "p:interview"),
            ("📝 Шаблон отчёта", "p:report"), ("📓 Журнал", "c:notes")],
 "method": [("✅ Геолокация", "p:geocheck"), ("🖼 Проверка фото", "p:imgcheck"),
            ("🎬 Проверка видео", "p:vidcheck"), ("🧭 Цикл расследования", "p:cycle"),
            ("🛡 Безопасность", "p:opsec"), ("📊 Источник", "p:source"),
            ("📝 Отчёт", "p:report")],
 "res": [("🔎 Найти ресурс", "t:find")] + [(l, "r:" + k) for k, l in RCATS],
 "learn": [("📚 Ресурсы для учёбы", "r:learn"), ("📖 Глоссарий", "t:gloss"),
           ("🧭 Цикл расследования", "p:cycle"), ("🎯 Тренировка", "p:train")],
 "utils": [("#️⃣ Хэши", "t:hash"), ("🔤 Base64 →", "t:b64"), ("🔡 Base64 ←", "t:unb64"),
           ("🔄 ROT13", "t:rot13"), ("🔢 Hex →", "t:hex"), ("🔣 Hex ←", "t:unhex"),
           ("🔗 URL encode", "t:urlenc"), ("🔗 URL decode", "t:urldec"),
           ("🧪 Достать IOC", "t:extract"), ("🔒 Defang", "t:defang"),
           ("🔓 Refang", "t:refang"), ("⏱ Unix-время", "t:ts")],
 "notes": [("➕ Добавить", "t:note"), ("📖 Мои заметки", "t:notes"),
           ("📤 Экспорт в файл", "t:exportnotes"), ("🗑 Удалить №", "t:delnote"),
           ("🧹 Очистить всё", "t:clearnotes")],
}


# ================= МЕНЮ =================
def main_kb():
    return M([
      [B("🔎 OSINT", callback_data="c:osint"), B("🌍 GEOINT", callback_data="c:geoint")],
      [B("🧠 HUMINT", callback_data="c:humint"), B("📚 Методология", callback_data="c:method")],
      [B("🔍 Поиск", callback_data="t:find"), B("🌐 Ресурсы", callback_data="c:res")],
      [B("🧮 Утилиты", callback_data="c:utils"), B("📝 Заметки", callback_data="c:notes")],
      [B("🎓 Обучение", callback_data="c:learn"), B("📟 Команды", callback_data="p:cmds")],
      [B("⚖️ Этика", callback_data="p:ethics")],
    ])


def cat_kb(key):
    items = CATS.get(key, [])
    rows = [[B(l, callback_data=d) for l, d in items[i:i + 2]] for i in range(0, len(items), 2)]
    rows.append([B("⬅️ Меню", callback_data="m:main")])
    return M(rows)


def cat_of(item):
    for k, items in CATS.items():
        if any(d == item for _, d in items):
            return k
    return None


def back_kb(item):
    rows = []
    k = None if item == "t:find" else cat_of(item)
    if k:
        rows.append([B("⬅️ Назад", callback_data="c:" + k)])
    rows.append([B("🏠 Меню", callback_data="m:main")])
    return M(rows)


async def show(q, text, kb):
    try:
        await q.edit_message_text(text[:4000], reply_markup=kb, disable_web_page_preview=True)
    except BadRequest:
        pass


def res_text(key):
    label = dict(RCATS).get(key, "Ресурсы")
    items = []
    for cat, n, u, d, _ in RES:
        if cat == key:
            items.append("• " + n + " — " + d + "\n" + u)
    return label + "\n\n" + "\n\n".join(items) + "\n\nАдреса и условия сайтов могут меняться."


async def say(u, text):
    text = text or "(пусто)"
    for i in range(0, len(text), 3900):
        await u.message.reply_text(text[i:i + 3900], disable_web_page_preview=True)


async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    c.user_data.pop("wait", None)
    await u.message.reply_text("Выбери раздел:", reply_markup=main_kb())


async def help_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    await say(u, TOPICS["cmds"])


async def button(u: Update, c: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query
    await q.answer()
    kind, _, key = q.data.partition(":")
    uid = q.from_user.id
    if kind == "m":
        c.user_data.pop("wait", None)
        await show(q, "Выбери раздел:", main_kb())
    elif kind == "c":
        c.user_data.pop("wait", None)
        await show(q, TOPICS.get(key, "Раздел"), cat_kb(key))
    elif kind == "p":
        c.user_data.pop("wait", None)
        await show(q, TOPICS[key], back_kb("p:" + key))
    elif kind == "r":
        c.user_data.pop("wait", None)
        await show(q, res_text(key), back_kb("r:" + key))
    elif kind == "t":
        if key == "notes":
            await q.message.reply_text(notes_text(uid), disable_web_page_preview=True)
            return
        if key == "exportnotes":
            bio = io.BytesIO(notes_text(uid, None).encode("utf-8"))
            bio.name = "notes.txt"
            await q.message.reply_document(bio)
            return
        if key == "clearnotes":
            d = load_notes()
            d.pop(str(uid), None)
            save_notes(d)
            await q.message.reply_text("Все заметки удалены.")
            return
        c.user_data["wait"] = key
        txt = PROMPTS[key] + "\n\nМожно отправлять несколько раз подряд."
        await show(q, txt, back_kb("t:" + key))


# ================= СЕТЬ =================
UA = {"User-Agent": "osint-helper-bot/3.0 (telegram bot)"}


async def jget(url, params=None, timeout=12, headers=None):
    h = dict(UA)
    if headers:
        h.update(headers)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=h) as cl:
        r = await cl.get(url, params=params)
        r.raise_for_status()
        return r.json()


async def addr(lat, lon):
    try:
        p = {"lat": lat, "lon": lon, "format": "jsonv2", "accept-language": "ru", "zoom": 16}
        j = await jget("https://nominatim.openstreetmap.org/reverse", p, timeout=6)
        return j.get("display_name")
    except Exception:
        return None


# ================= КООРДИНАТЫ =================
DMS = re.compile(r"""(\d{1,3})\s*[°º]\s*(\d{1,2})\s*['′]\s*(\d{1,2}(?:\.\d+)?)\s*["″]?\s*([NSEWnsew])""")
DEC = re.compile(r"(-?\d{1,2}\.\d+)[,;\s]+(-?\d{1,3}\.\d+)")


def parse_coords(t):
    dms = DMS.findall(t)
    if len(dms) >= 2:
        lat = lon = None
        for d, m, s, h in dms[:2]:
            v = int(d) + int(m) / 60 + float(s) / 3600
            h = h.upper()
            if h in "SW":
                v = -v
            if h in "NS":
                lat = v
            else:
                lon = v
        if lat is not None and lon is not None:
            return lat, lon
    m = DEC.search(t)
    if m:
        return float(m.group(1)), float(m.group(2))
    return None


def to_dms(v, pos, neg):
    a = abs(v)
    d = int(a)
    mi = int((a - d) * 60)
    s = ((a - d) * 60 - mi) * 60
    return str(d) + "°" + str(mi) + "'" + format(s, ".1f") + '"' + (pos if v >= 0 else neg)


async def send_coords(u: Update, lat, lon):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        await say(u, "Координаты вне допустимого диапазона.")
        return
    a = await addr(lat, lon)
    lines = [
        "📍 " + format(lat, ".6f") + ", " + format(lon, ".6f"),
        to_dms(lat, "N", "S") + " " + to_dms(lon, "E", "W"),
    ]
    if a:
        lines.append("🏠 " + a)
    lines.append("")
    lines.append("Google: https://maps.google.com/?q=" + str(lat) + "," + str(lon))
    lines.append("OSM: https://www.openstreetmap.org/?mlat=" + str(lat) + "&mlon=" + str(lon) + "&zoom=16")
    lines.append("Тени/солнце: https://www.suncalc.org/#/" + str(lat) + "," + str(lon) + ",16/")
    lines.append("Подробнее: /sun " + format(lat, ".4f") + " " + format(lon, ".4f"))
    await say(u, "\n".join(lines))
    await u.message.reply_location(lat, lon)


async def coords_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    r = parse_coords(" ".join(c.args))
    if not r:
        await say(u, "Пример: /coords 48.8584, 2.2945\nили /coords 48°51'30\"N 2°17'40\"E")
        return
    await send_coords(u, *r)


async def geocode(u: Update, c: ContextTypes.DEFAULT_TYPE):
    q = " ".join(c.args)
    if not q:
        await say(u, "Пример: /geocode Эйфелева башня Париж")
        return
    await u.effective_chat.send_action("typing")
    try:
        p = {"q": q, "format": "jsonv2", "limit": 5, "accept-language": "ru"}
        js = await jget("https://nominatim.openstreetmap.org/search", p)
    except Exception:
        await say(u, "Сервис поиска мест сейчас недоступен. Попробуй позже.")
        return
    if not js:
        await say(u, "Ничего не найдено. Попробуй уточнить запрос.")
        return
    out = ["🗺 «" + q + "»\n"]
    for i, p in enumerate(js, 1):
        name = p.get("display_name", "?")
        la = float(p["lat"])
        lo = float(p["lon"])
        link = "https://www.openstreetmap.org/?mlat=" + p["lat"] + "&mlon=" + p["lon"] + "&zoom=15"
        out.append(str(i) + ". " + name + "\n" + format(la, ".5f") + ", " + format(lo, ".5f") + "\n" + link)
    await say(u, "\n\n".join(out))
    await u.message.reply_location(float(js[0]["lat"]), float(js[0]["lon"]))


async def dist(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        a, b, x, y = map(float, c.args[:4])
    except Exception:
        await say(u, "Пример: /dist 48.8584 2.2945 51.5007 -0.1246")
        return
    p1, p2, dl = radians(a), radians(x), radians(y - b)
    h = sin((p2 - p1) / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    km = 2 * 6371.0088 * asin(sqrt(h))
    az = (degrees(atan2(sin(dl) * cos(p2),
          cos(p1) * sin(p2) - sin(p1) * cos(p2) * cos(dl))) + 360) % 360
    miles = km * 0.621371
    await say(u, "📏 " + format(km, ".2f") + " км (" + format(miles, ".2f") + " миль)\n🧭 Азимут: " + format(az, ".1f") + "°")


async def dest(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        lat, lon, az, km = map(float, c.args[:4])
    except Exception:
        await say(u, "Пример: /dest 48.8584 2.2945 90 10\n(азимут в градусах, расстояние в км)")
        return
    d = km / 6371.0088
    br, p1, l1 = radians(az), radians(lat), radians(lon)
    p2 = asin(sin(p1) * cos(d) + cos(p1) * sin(d) * cos(br))
    l2 = l1 + atan2(sin(br) * sin(d) * cos(p1), cos(d) - sin(p1) * sin(p2))
    await send_coords(u, degrees(p2), (degrees(l2) + 540) % 360 - 180)


async def shadow(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        h, s = map(float, c.args[:2])
        assert h > 0 and s > 0
    except Exception:
        await say(u, "Пример: /shadow 1.8 2.5\n(высота объекта и длина его тени в одних единицах)")
        return
    el = degrees(atan(h / s))
    await say(u,
      "☀️ Высота Солнца над горизонтом: " + format(el, ".1f") + "°\n"
      "Зенитный угол: " + format(90 - el, ".1f") + "°\n\n"
      "Сравни с высотой Солнца в SunCalc.org для нужной даты и места: "
      "так можно оценить время суток или отсеять неверные локации.")


async def sun(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        lat, lon = float(c.args[0]), float(c.args[1])
        date = c.args[2] if len(c.args) > 2 else datetime.now(timezone.utc).strftime("%Y-%m-%d")
        datetime.strptime(date, "%Y-%m-%d")
    except Exception:
        await say(u, "Пример: /sun 48.8584 2.2945 2024-05-01")
        return
    try:
        p = {"lat": lat, "lng": lon, "date": date, "formatted": 0}
        j = await jget("https://api.sunrise-sunset.org/json", p)
        r = j["results"]
        assert j.get("status") == "OK"
    except Exception:
        await say(u, "Не удалось получить данные. Проверь координаты и дату.")
        return
    dl = int(r.get("day_length", 0))
    lines = [
        "🌅 " + format(lat, ".4f") + ", " + format(lon, ".4f") + " · " + date + " (время UTC)",
        "",
        "Рассвет (гражд.): " + r["civil_twilight_begin"][11:16],
        "Восход: " + r["sunrise"][11:16],
        "Солнечный полдень: " + r["solar_noon"][11:16],
        "Закат: " + r["sunset"][11:16],
        "Сумерки до: " + r["civil_twilight_end"][11:16],
        "Длина дня: " + str(dl // 3600) + " ч " + str(dl % 3600 // 60) + " мин",
        "",
        "Подсказка: сдвиг солнечного полудня от 12:00 UTC даёт грубую оценку долготы "
        "(1 час = 15°, без поправки на уравнение времени).",
    ]
    await say(u, "\n".join(lines))


async def wx(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        lat, lon, date = float(c.args[0]), float(c.args[1]), c.args[2]
        datetime.strptime(date, "%Y-%m-%d")
        hour = int(c.args[3]) if len(c.args) > 3 else None
    except Exception:
        await say(u, "Пример: /wx 48.8584 2.2945 2024-05-01 14\n(час в UTC, можно не указывать)")
        return
    await u.effective_chat.send_action("typing")
    try:
        p = {"latitude": lat, "longitude": lon, "start_date": date, "end_date": date,
             "hourly": "temperature_2m,cloud_cover,precipitation,wind_speed_10m", "timezone": "UTC"}
        j = await jget("https://archive-api.open-meteo.com/v1/archive", p)
        h = j["hourly"]
    except Exception:
        await say(u, "Не удалось получить погоду. Проверь координаты и дату.")
        return

    def clean(a):
        return [x for x in a if x is not None]

    t = clean(h["temperature_2m"])
    cl = clean(h["cloud_cover"])
    pr = clean(h["precipitation"])
    wd = clean(h["wind_speed_10m"])
    if not t:
        await say(u, "Данных за эту дату нет (архив отстаёт на несколько дней).")
        return
    out = ["🌦 " + format(lat, ".4f") + ", " + format(lon, ".4f") + " · " + date + " (UTC)", ""]
    out.append("Температура: " + format(min(t), ".1f") + "…" + format(max(t), ".1f") + " °C")
    if cl:
        out.append("Облачность в среднем: " + format(sum(cl) / len(cl), ".0f") + "%")
    if pr:
        out.append("Осадки за сутки: " + format(sum(pr), ".1f") + " мм")
    if wd:
        out.append("Ветер до: " + format(max(wd), ".0f") + " км/ч")
    if hour is not None and 0 <= hour <= 23:
        def at(k):
            v = h[k][hour]
            return "н/д" if v is None else str(v)
        out.append("")
        out.append("В " + format(hour, "02d") + ":00 UTC: " + at("temperature_2m") + " °C, облачность "
                   + at("cloud_cover") + "%, осадки " + at("precipitation") + " мм, ветер "
                   + at("wind_speed_10m") + " км/ч")
    await say(u, "\n".join(out))


# ================= ВРЕМЯ =================
async def time_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if not c.args:
        await say(u, "Примеры:\n/time Europe/Moscow\n/time Asia/Tashkent 2024-05-01 14:30\n"
                     "(второй вариант переводит местное время в UTC)")
        return
    try:
        z = ZoneInfo(c.args[0])
    except Exception:
        await say(u, "Неизвестная зона. Формат: Continent/City, например Europe/Moscow.")
        return
    if len(c.args) >= 3:
        try:
            dt = datetime.strptime(c.args[1] + " " + c.args[2], "%Y-%m-%d %H:%M").replace(tzinfo=z)
        except ValueError:
            await say(u, "Формат даты: 2024-05-01 14:30")
            return
        utc = dt.astimezone(timezone.utc)
        await say(u, dt.strftime("%Y-%m-%d %H:%M") + " (" + c.args[0] + ") = " + utc.strftime("%Y-%m-%d %H:%M") + " UTC")
    else:
        now = datetime.now(timezone.utc)
        await say(u, "UTC: " + now.strftime("%Y-%m-%d %H:%M") + "\n" + c.args[0] + ": "
                  + now.astimezone(z).strftime("%Y-%m-%d %H:%M"))


async def ts(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        v = float(c.args[0]) if c.args else datetime.now(timezone.utc).timestamp()
        if v > 1e11:
            v /= 1000
        d = datetime.fromtimestamp(v, timezone.utc)
        await say(u, d.strftime("%Y-%m-%d %H:%M:%S") + " UTC\nUnix: " + str(int(v)))
    except Exception:
        await say(u, "Пример: /ts 1700000000")


# ================= ДОМЕНЫ, IP, ССЫЛКИ =================
DOM = re.compile(r"^[a-z0-9.-]+\.[a-z]{2,}$")


def get_domain(c):
    if not c.args:
        return None
    d = c.args[0].lower().replace("https://", "").replace("http://", "").split("/")[0]
    return d if DOM.match(d) else None


async def dork(u: Update, c: ContextTypes.DEFAULT_TYPE):
    d = get_domain(c)
    if not d:
        await say(u, "Пример: /dork example.com")
        return
    qs = ["site:" + d, "site:" + d + " filetype:pdf",
          "site:" + d + " filetype:xlsx OR filetype:docx",
          "site:" + d + ' intitle:"index of"', "site:" + d + " inurl:login",
          "site:*." + d + " -www"]
    out = "🔎 Dorks для " + d + "\n\n"
    for q in qs:
        out += q + "\nhttps://www.google.com/search?q=" + quote_plus(q) + "\n\n"
    await say(u, out)


async def rdap_domain(d):
    j = await jget("https://rdap.org/domain/" + d, timeout=12)
    ev = {}
    for e in j.get("events", []):
        ev[e.get("eventAction")] = (e.get("eventDate") or "")[:10]
    ns = [n.get("ldhName", "").lower() for n in j.get("nameservers", [])]
    reg = None
    for e in j.get("entities", []):
        if "registrar" in e.get("roles", []):
            for item in e.get("vcardArray", [None, []])[1]:
                if item and item[0] == "fn":
                    reg = item[3]
    return ev, ns, reg, j.get("status", [])


async def dns_q(name, typ):
    j = await jget("https://cloudflare-dns.com/dns-query", {"name": name, "type": typ},
                   timeout=8, headers={"accept": "application/dns-json"})
    return [a.get("data", "") for a in j.get("Answer", [])]


async def domain(u: Update, c: ContextTypes.DEFAULT_TYPE):
    d = get_domain(c)
    if not d:
        await say(u, "Пример: /domain example.com")
        return
    await u.effective_chat.send_action("typing")
    types = ("A", "AAAA", "MX", "NS", "TXT")
    res = await asyncio.gather(rdap_domain(d), *[dns_q(d, t) for t in types], return_exceptions=True)
    out = ["🌐 " + d + "\n"]
    r = res[0]
    if isinstance(r, Exception):
        out.append("RDAP: данных нет (зона может не поддерживаться)")
    else:
        ev, ns, reg, st = r
        if ev.get("registration"):
            out.append("📅 Создан: " + ev["registration"])
        if ev.get("last changed"):
            out.append("🔄 Изменён: " + ev["last changed"])
        if ev.get("expiration"):
            out.append("⏳ Истекает: " + ev["expiration"])
        if reg:
            out.append("🏢 Регистратор: " + reg)
        if ns:
            out.append("NS (реестр): " + ", ".join(ns[:6]))
        if st:
            out.append("Статус: " + ", ".join(st[:4]))
    out.append("\nDNS:")
    got = False
    for t, rr in zip(types, res[1:]):
        if isinstance(rr, Exception) or not rr:
            continue
        got = True
        out.append(t + ": " + "; ".join(x[:110] for x in rr[:6]))
    if not got:
        out.append("записи не получены")
    out.append("\nСсылки:")
    out.append("whois: https://who.is/whois/" + d)
    out.append("crt.sh: https://crt.sh/?q=" + d)
    out.append("Архив: https://web.archive.org/web/*/" + d)
    out.append("urlscan: https://urlscan.io/search/#" + d)
    out.append("VirusTotal: https://www.virustotal.com/gui/domain/" + d)
    out.append("\nПоддомены: /subs " + d)
    await say(u, "\n".join(out))


async def subs(u: Update, c: ContextTypes.DEFAULT_TYPE):
    d = get_domain(c)
    if not d:
        await say(u, "Пример: /subs example.com")
        return
    await u.effective_chat.send_action("typing")
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=UA) as cl:
            r = await cl.get("https://crt.sh/", params={"q": "%." + d, "output": "json"})
            r.raise_for_status()
            data = r.json()
    except Exception:
        await say(u, "crt.sh не ответил (сервис часто перегружен). Открой вручную:\nhttps://crt.sh/?q=%25." + d)
        return
    names = set()
    for row in data:
        for n in row.get("name_value", "").split("\n"):
            n = n.strip().lower().lstrip("*.")
            if n.endswith(d):
                names.add(n)
    lst = sorted(names)
    if not lst:
        await say(u, "Поддомены в сертификатах не найдены.")
        return
    more = ("\n… и ещё " + str(len(lst) - 80)) if len(lst) > 80 else ""
    await say(u, "🧬 Поддомены " + d + " (" + str(len(lst)) + "):\n\n" + "\n".join(lst[:80]) + more)


async def ip_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        ip = ipaddress.ip_address(c.args[0])
    except Exception:
        await say(u, "Пример: /ip 8.8.8.8")
        return
    if not ip.is_global:
        await say(u, "Это не публичный IP-адрес.")
        return
    await u.effective_chat.send_action("typing")
    out = ["🛰 " + str(ip) + "\n"]
    try:
        j = await jget("https://rdap.org/ip/" + str(ip), timeout=12)
        out.append("Сеть: " + str(j.get("name", "?")) + " (" + str(j.get("startAddress", "?"))
                   + " – " + str(j.get("endAddress", "?")) + ")")
        if j.get("country"):
            out.append("Страна по реестру: " + j["country"])
        out.append("Реестр показывает, кому выдана сеть, а не где физически находится пользователь.")
    except Exception:
        out.append("RDAP сейчас недоступен.")
    s = str(ip)
    out.append("")
    out.append("ipinfo: https://ipinfo.io/" + s)
    out.append("Shodan: https://www.shodan.io/host/" + s)
    out.append("Censys: https://search.censys.io/hosts/" + s)
    out.append("AbuseIPDB: https://www.abuseipdb.com/check/" + s)
    out.append("VirusTotal: https://www.virustotal.com/gui/ip-address/" + s)
    out.append("BGP: https://bgp.he.net/ip/" + s)
    await say(u, "\n".join(out))


def get_url(c):
    if c.args and c.args[0].startswith(("http://", "https://")):
        return c.args[0]
    return None


async def rev(u: Update, c: ContextTypes.DEFAULT_TYPE):
    url = get_url(c)
    if not url:
        await say(u, "Пример: /rev https://site.com/photo.jpg\n(нужна прямая ссылка на картинку)")
        return
    e = quote_plus(url)
    lines = [
        "🔁 Обратный поиск",
        "",
        "Google Lens: https://lens.google.com/uploadbyurl?url=" + e,
        "TinEye: https://tineye.com/search?url=" + e,
        "Yandex: https://yandex.com/images/search?rpt=imageview&url=" + e,
        "Bing: https://www.bing.com/images/search?view=detailv2&iss=sbi&q=imgurl:" + e,
    ]
    await say(u, "\n".join(lines))


async def archive(u: Update, c: ContextTypes.DEFAULT_TYPE):
    url = get_url(c)
    if not url:
        await say(u, "Пример: /archive https://example.com/page")
        return
    await u.effective_chat.send_action("typing")
    out = ["🗄 Архив страницы\n"]
    try:
        j = await jget("https://archive.org/wayback/available", {"url": url}, timeout=12)
        snap = j.get("archived_snapshots", {}).get("closest")
        if snap:
            t = snap["timestamp"]
            when = t[:4] + "-" + t[4:6] + "-" + t[6:8] + " " + t[8:10] + ":" + t[10:12] + " UTC"
            out.append("Ближайшая копия: " + when + "\n" + snap["url"])
        else:
            out.append("Копий в веб-архиве не найдено.")
    except Exception:
        out.append("Проверка архива сейчас недоступна.")
    out.append("")
    out.append("Все копии: https://web.archive.org/web/*/" + url)
    out.append("Сохранить сейчас: https://web.archive.org/save/" + url)
    out.append("archive.ph: https://archive.ph/newest/" + url)
    await say(u, "\n".join(out))


async def wiki(u: Update, c: ContextTypes.DEFAULT_TYPE):
    q = " ".join(c.args)
    if not q:
        await say(u, "Пример: /wiki Bellingcat")
        return
    lang = "ru" if re.search("[а-яё]", q.lower()) else "en"
    try:
        p = {"action": "query", "list": "search", "srsearch": q,
             "format": "json", "srlimit": 5, "utf8": 1}
        j = await jget("https://" + lang + ".wikipedia.org/w/api.php", p)
        hits = j["query"]["search"]
    except Exception:
        await say(u, "Википедия сейчас недоступна.")
        return
    if not hits:
        await say(u, "Ничего не найдено.")
        return
    out = ["📖 Википедия (" + lang + "): «" + q + "»\n"]
    for h in hits:
        sn = html.unescape(re.sub(r"<[^>]+>", "", h.get("snippet", "")))
        link = "https://" + lang + ".wikipedia.org/wiki/" + quote(h["title"].replace(" ", "_"))
        out.append("• " + h["title"] + "\n" + sn + "\n" + link)
    await say(u, "\n\n".join(out))


# ================= ПОИСК ПО БОТУ =================
def tokens(q):
    return [t for t in re.split(r"\W+", q.lower()) if len(t) >= 2]


def stem(t):
    return t[:6] if len(t) > 6 else t


def score(title, tags, desc, toks):
    s = 0
    for t in toks:
        st = stem(t)
        if st in title:
            s += 3
        elif st in tags:
            s += 2
        elif st in desc:
            s += 1
    return s


async def find(u: Update, c: ContextTypes.DEFAULT_TYPE):
    q = " ".join(c.args).strip()
    toks = tokens(q)
    if not toks:
        await say(u, "Пример: /find самолёты\nили /find спутниковые снимки")
        return
    rs = []
    for cat, n, url, d, tg in RES:
        s = score(n.lower(), tg.lower(), d.lower(), toks)
        if s:
            rs.append((s, n, url, d))
    rs.sort(key=lambda x: -x[0])
    gl = []
    for k, v in GLOSS.items():
        s = score(k.lower(), "", v.lower(), toks)
        if s:
            gl.append((s, k, v))
    gl.sort(key=lambda x: -x[0])
    tl = []
    for cmd, d, tg in TOOLS_IDX:
        s = score(cmd, tg.lower(), d.lower(), toks)
        if s:
            tl.append((s, cmd, d))
    tl.sort(key=lambda x: -x[0])
    out = ["🔍 «" + q + "»\n"]
    if rs:
        out.append("📚 Ресурсы:")
        for _, n, url, d in rs[:6]:
            out.append("• " + n + " — " + d + "\n" + url)
        out.append("")
    if gl:
        out.append("📖 Термины:")
        for _, k, v in gl[:3]:
            out.append("• " + k + ": " + v)
        out.append("")
    if tl:
        out.append("🧰 Команды бота:")
        for _, cmd, d in tl[:5]:
            out.append("/" + cmd + " — " + d)
        out.append("")
    if not (rs or gl or tl):
        out.append("В каталоге ничего не нашлось. Попробуй другие слова.\n")
    e = quote_plus(q)
    out.append("🌐 Искать в сети:")
    out.append("Google: https://www.google.com/search?q=" + e)
    out.append("DuckDuckGo: https://duckduckgo.com/?q=" + e)
    out.append("Yandex: https://yandex.com/search/?text=" + e)
    out.append("Bing: https://www.bing.com/search?q=" + e)
    out.append("")
    out.append("Википедия: /wiki " + q)
    await say(u, "\n".join(out))


async def gloss(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args).strip().lower()
    if not t or t == "список":
        await say(u, "📖 Глоссарий\n\n" + ", ".join(GLOSS))
        return
    hits = [(k, v) for k, v in GLOSS.items() if t in k.lower()]
    if not hits:
        hits = [(k, v) for k, v in GLOSS.items() if t in v.lower()]
    if not hits:
        await say(u, "Термин не найден. Отправь «список», чтобы увидеть все.")
        return
    await say(u, "\n\n".join(k + "\n" + v for k, v in hits[:6]))


# ================= УТИЛИТЫ =================
async def hash_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /hash привет")
        return
    b = t.encode()
    await say(u, "MD5: " + hashlib.md5(b).hexdigest() + "\nSHA1: " + hashlib.sha1(b).hexdigest()
              + "\nSHA256: " + hashlib.sha256(b).hexdigest())


async def b64(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    await say(u, base64.b64encode(t.encode()).decode() if t else "Пример: /b64 привет")


async def unb64(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        await say(u, base64.b64decode(" ".join(c.args), validate=True).decode("utf-8", "replace"))
    except Exception:
        await say(u, "Не похоже на корректный base64.")


async def rot13(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    await say(u, codecs.encode(t, "rot_13") if t else "Пример: /rot13 hello")


async def hex_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    await say(u, t.encode().hex() if t else "Пример: /hex привет")


async def unhex(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        await say(u, bytes.fromhex("".join(c.args)).decode("utf-8", "replace"))
    except Exception:
        await say(u, "Не похоже на корректный hex.")


async def urlenc(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    await say(u, quote(t, safe="") if t else "Пример: /urlenc привет мир")


async def urldec(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    await say(u, unquote(t) if t else "Пример: /urldec %D0%BF%D1%80%D0%B8%D0%B2%D0%B5%D1%82")


async def defang(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /defang https://example.com/page")
        return
    t = t.replace("http", "hxxp").replace("HTTP", "HXXP").replace(".", "[.]")
    await say(u, t)


async def refang(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /refang hxxps://example[.]com")
        return
    pairs = (("[.]", "."), ("(.)", "."), ("[:]", ":"), ("hxxp", "http"), ("hXXp", "http"), ("HXXP", "HTTP"))
    for a, b_ in pairs:
        t = t.replace(a, b_)
    await say(u, t)


URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.I)
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
HASH_RE = re.compile(r"\b(?:[a-fA-F0-9]{64}|[a-fA-F0-9]{40}|[a-fA-F0-9]{32})\b")
DOM_RE = re.compile(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", re.I)


async def extract(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /extract текст со ссылками, IP и хэшами")
        return
    urls = sorted(set(URL_RE.findall(t)))
    ips = []
    for x in set(IP_RE.findall(t)):
        try:
            ipaddress.ip_address(x)
            ips.append(x)
        except ValueError:
            pass
    hashes = sorted(set(HASH_RE.findall(t)))
    ipset = set(ips)
    doms = sorted({d.lower() for d in DOM_RE.findall(t) if d not in ipset})
    if not (urls or ips or hashes or doms):
        await say(u, "Ничего не найдено.")
        return
    out = ["🧪 Найдено:\n"]
    if urls:
        out.append("Ссылки (" + str(len(urls)) + "):\n" + "\n".join(urls[:40]))
    if ips:
        out.append("IP (" + str(len(ips)) + "):\n" + "\n".join(sorted(ips)[:40]))
    if doms:
        out.append("Домены (" + str(len(doms)) + "):\n" + "\n".join(doms[:60]))
    if hashes:
        out.append("Хэши (" + str(len(hashes)) + "):\n" + "\n".join(hashes[:40]))
    await say(u, "\n\n".join(out))


# ================= ЗАМЕТКИ =================
NOTES_FILE = "notes.json"


def load_notes():
    try:
        with open(NOTES_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_notes(d):
    try:
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
    except Exception:
        pass


def notes_text(uid, cap=4000):
    lst = load_notes().get(str(uid), [])
    if not lst:
        return "Заметок пока нет."
    parts = []
    for i, n in enumerate(lst, 1):
        parts.append(str(i) + ". [" + n["t"] + " UTC]\n" + n["x"])
    t = "\n\n".join(parts)
    return t[:cap] if cap else t


async def note(u: Update, c: ContextTypes.DEFAULT_TYPE):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /note нашёл первоисточник видео, ссылка ...")
        return
    d = load_notes()
    lst = d.setdefault(str(u.effective_user.id), [])
    lst.append({"t": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "x": t[:1000]})
    save_notes(d)
    await say(u, "Заметка №" + str(len(lst)) + " сохранена.")


async def notes(u: Update, c: ContextTypes.DEFAULT_TYPE):
    await say(u, notes_text(u.effective_user.id))


async def delnote(u: Update, c: ContextTypes.DEFAULT_TYPE):
    d = load_notes()
    lst = d.get(str(u.effective_user.id), [])
    try:
        lst.pop(int(c.args[0]) - 1)
        save_notes(d)
        await say(u, "Удалено.")
    except Exception:
        await say(u, "Пример: /delnote 2")


async def clearnotes(u: Update, c: ContextTypes.DEFAULT_TYPE):
    d = load_notes()
    d.pop(str(u.effective_user.id), None)
    save_notes(d)
    await say(u, "Все заметки удалены.")


# ================= EXIF =================
def dms_to_dec(t, ref):
    v = float(t[0]) + float(t[1]) / 60 + float(t[2]) / 3600
    return -v if ref in ("S", "W") else v


async def exif_doc(u: Update, c: ContextTypes.DEFAULT_TYPE):
    f = await u.message.document.get_file()
    data = await f.download_as_bytearray()
    try:
        ex = Image.open(io.BytesIO(bytes(data))).getexif()
    except Exception:
        await say(u, "Не удалось прочитать изображение.")
        return
    sub = ex.get_ifd(0x8769)
    gps = ex.get_ifd(0x8825)
    lines = ["🖼 EXIF"]
    make = str(ex.get(271, ""))
    model = str(ex.get(272, ""))
    if make or model:
        cam = (make + " " + model).strip()
        lines.append("Камера: " + cam)
    dt = sub.get(36867) or ex.get(306)
    if dt:
        lines.append("Дата съёмки: " + str(dt))
    if ex.get(305):
        lines.append("ПО: " + str(ex.get(305)))
    if gps.get(2) and gps.get(4):
        lat = dms_to_dec(gps[2], gps.get(1, "N"))
        lon = dms_to_dec(gps[4], gps.get(3, "E"))
        lines.append("GPS: " + format(lat, ".6f") + ", " + format(lon, ".6f"))
        lines.append("https://maps.google.com/?q=" + str(lat) + "," + str(lon))
        if dt:
            day = str(dt)[:10].replace(":", "-")
            lines.append("Погода в тот день: /wx " + format(lat, ".4f") + " " + format(lon, ".4f") + " " + day)
    else:
        lines.append("GPS: нет")
    if len(lines) == 2 and lines[1] == "GPS: нет":
        lines.insert(1, "Метаданных почти нет (возможно, очищены).")
    await say(u, "\n".join(lines))


async def photo_msg(u: Update, c: ContextTypes.DEFAULT_TYPE):
    await say(u, "Telegram удаляет метаданные из обычных фото. Отправь снимок как файл "
                 "(скрепка → Файл), и я проверю EXIF.")


# ================= ТЕКСТ =================
COMMANDS = {
 "find": find, "gloss": gloss, "wiki": wiki, "coords": coords_cmd, "geocode": geocode,
 "dist": dist, "dest": dest, "shadow": shadow, "sun": sun, "wx": wx, "time": time_cmd,
 "ts": ts, "dork": dork, "domain": domain, "subs": subs, "ip": ip_cmd, "rev": rev,
 "archive": archive, "hash": hash_cmd, "b64": b64, "unb64": unb64, "rot13": rot13,
 "hex": hex_cmd, "unhex": unhex, "urlenc": urlenc, "urldec": urldec, "defang": defang,
 "refang": refang, "extract": extract, "note": note, "delnote": delnote,
}


async def text_msg(u: Update, c: ContextTypes.DEFAULT_TYPE):
    w = c.user_data.get("wait")
    if w in COMMANDS:
        c.args = u.message.text.split()
        await COMMANDS[w](u, c)
        return
    r = parse_coords(u.message.text)
    if r:
        await send_coords(u, *r)
        return
    if u.effective_chat.type == "private":
        await say(u, "Не понял. /menu — меню, /find слово — поиск по ресурсам.")


async def on_error(u, c: ContextTypes.DEFAULT_TYPE):
    print("Ошибка:", c.error)


# ================= ЗАПУСК =================
class Ping(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    do_HEAD = do_GET

    def log_message(self, *a):
        pass


def run_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Ping).serve_forever()


async def post_init(app):
    await app.bot.set_my_commands([
      BotCommand("menu", "Главное меню"), BotCommand("find", "Поиск по ресурсам и боту"),
      BotCommand("coords", "Конвертер координат"), BotCommand("geocode", "Место → координаты"),
      BotCommand("sun", "Восход, закат, полдень"), BotCommand("wx", "Погода в прошлом"),
      BotCommand("domain", "Анализ домена"), BotCommand("subs", "Поддомены"),
      BotCommand("ip", "Данные по IP"), BotCommand("rev", "Обратный поиск фото"),
      BotCommand("archive", "Веб-архив"), BotCommand("wiki", "Википедия"),
      BotCommand("gloss", "Глоссарий"), BotCommand("extract", "Достать IOC из текста"),
      BotCommand("note", "Добавить заметку"), BotCommand("notes", "Мои заметки"),
    ])


def main():
    threading.Thread(target=run_server, daemon=True).start()
    asyncio.set_event_loop(asyncio.new_event_loop())
    app = Application.builder().token(os.environ["BOT_TOKEN"]).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", start))
    app.add_handler(CommandHandler("help", help_cmd))
    for name, fn in COMMANDS.items():
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(CommandHandler("notes", notes))
    app.add_handler(CommandHandler("clearnotes", clearnotes))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.Document.IMAGE, exif_doc))
    app.add_handler(MessageHandler(filters.PHOTO, photo_msg))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_msg))
    app.add_error_handler(on_error)
    app.run_polling()


if __name__ == "__main__":
    main()
