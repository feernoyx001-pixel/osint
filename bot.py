import os, re, io, json, html, time, random, socket, codecs, asyncio, threading
import hashlib, base64, difflib, ipaddress, unicodedata
from types import SimpleNamespace
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from math import radians, degrees, sin, cos, tan, asin, acos, sqrt, atan2, atan
from urllib.parse import quote_plus, quote, unquote, urlparse, urljoin
from http.server import BaseHTTPRequestHandler, HTTPServer
import httpx
from PIL import Image
from telegram import Update, BotCommand, InlineKeyboardButton as B, InlineKeyboardMarkup as M
from telegram.error import BadRequest
from telegram.ext import (Application, CommandHandler, CallbackQueryHandler, MessageHandler,
    TypeHandler, ApplicationHandlerStop, ContextTypes, filters)

VERSION = "4.0"
START_TIME = time.time()

# Если задана переменная ALLOWED_USERS (id через запятую), бот отвечает только этим людям
ALLOWED = set()
for _x in os.environ.get("ALLOWED_USERS", "").replace(" ", "").split(","):
    if _x.isdigit():
        ALLOWED.add(int(_x))

# ================= ТЕКСТЫ И СТРАНИЦЫ =================
TOPICS = {
 "osint": "🔎 OSINT\nСбор информации из открытых источников. Всегда проверяй источник дважды.\n\nВыбери инструмент:",
 "geoint": "🌍 GEOINT\nГеолокация, хронолокация и анализ места. Координаты можно просто прислать в чат.\n\nВыбери инструмент:",
 "geocalc": "🧮 Гео-расчёты\nРасстояния, точки, единицы измерения.",
 "humint": "🧠 HUMINT\nИнформация от людей: интервью, оценка источников. Этика и согласие обязательны.\n\nВыбери раздел:",
 "method": "📚 Методология\nЧек-листы, шаблоны и правила работы.",
 "utils": "🛠 Утилиты\nКодирование, хэши, коды стран, извлечение данных. Выбери инструмент и отправь текст.",
 "notes": "📝 Журнал расследования\nЗаметки с отметкой времени (UTC), теги #тег, поиск и резервная копия.\n"
   "На бесплатном Render файлы стираются при перезапуске: делай /backup и храни файл у себя.",
 "res": "🌐 Ресурсы и сайты\nВыбери категорию или найди нужное через поиск.",
 "learn": "🎓 Обучение\nКак учиться OSINT и геолокации.",
 "geocheck": "✅ Чек-лист геолокации\n\n"
   "1. Язык и алфавит вывесок (/script)\n2. Сторона движения, разметка, знаки\n"
   "3. Номера и цвета авто\n4. Тип застройки и архитектура\n"
   "5. Растительность и рельеф\n6. Тени → время и направление (/shadowtime)\n"
   "7. Погода на фото → сверь с /wx\n8. Уникальные объекты → поиск в OSM/Overpass\n"
   "9. Сверка со спутником и панорамами\n10. Подтверди минимум 2 независимыми признаками",
 "chronocheck": "🕒 Чек-лист хронолокации\n\n"
   "1. EXIF и метаданные: дата может быть ложной\n2. Тени: высота Солнца → /shadowtime\n"
   "3. Погода и осадки за дату → /wx\n4. Листва, снег, сезонные признаки\n"
   "5. Освещение: рассвет, закат, сумерки → /sunpath\n6. События на заднем плане: афиши, табло, часы\n"
   "7. Первая публикация и архивные копии (/archive)\n"
   "8. Помни про часовые пояса: переводи всё в UTC (/time)",
 "imgcheck": "🖼 Проверка фото\n\n"
   "1. Обратный поиск (/rev)\n2. EXIF: отправь снимок как файл\n"
   "3. Ищи первоисточник и самую раннюю публикацию\n"
   "4. Сверь погоду (/wx), тени и время (/sunpos)\n5. Сверь детали с картой и панорамами\n"
   "6. Сохрани копию страницы (/archive)\n"
   "7. Помни про монтаж и генерацию: ищи артефакты, странный текст, неправильные детали",
 "vidcheck": "🎬 Проверка видео\n\n"
   "1. Ключевые кадры → обратный поиск (InVID)\n2. Найди первую публикацию и автора\n"
   "3. Сверь тени, погоду, время суток\n4. Ориентиры → геолокация\n"
   "5. Звук: язык, акценты, фоновые шумы\n6. Признаки монтажа и дипфейка\n"
   "7. Сохрани копию и метаданные",
 "aicheck": "🤖 Признаки синтетических изображений\n\n"
   "• Руки, зубы, уши, украшения: лишние или слитые детали\n• Текст на вывесках нечитаем или с ошибками\n"
   "• Нелогичные тени и отражения\n• Слишком гладкая кожа, одинаковые лица в толпе\n"
   "• Фон «плывёт», повторяющиеся узоры\n• Нет метаданных камеры\n\n"
   "Ни один признак не доказывает подделку. Нужны несколько признаков и поиск первоисточника.",
 "evidence": "🗂 Документирование доказательств\n\n"
   "1. Сохрани архивную копию страницы (/archive)\n2. Сделай скриншот с видимыми датой и URL\n"
   "3. Скачай оригинальный файл и посчитай хэш\n4. Запиши время сбора в UTC (/note)\n"
   "5. Фиксируй, откуда получено и как найдено\n6. Храни оригиналы отдельно от рабочих копий",
 "cycle": "🧭 Цикл расследования\n\n"
   "1. Чёткий вопрос\n2. План: какие источники и методы\n3. Сбор данных с архивацией\n"
   "4. Обработка и сверка источников\n5. Анализ и оценка достоверности\n"
   "6. Отчёт и уровень уверенности\n7. Новые вопросы → снова к пункту 1",
 "bias": "🧠 Когнитивные искажения аналитика\n\n"
   "• Подтверждение: ищем только то, что поддерживает версию\n• Якорение: слишком верим первой информации\n"
   "• Доступность: переоцениваем то, что на виду\n• Группомыслие: подстраиваемся под команду\n"
   "• Ошибка выжившего: видим только успешные кейсы\n\n"
   "Защита: проверяй альтернативные версии, привлекай «адвоката дьявола», фиксируй уровень уверенности.",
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
   "Пт: мини-отчёт по шаблону\nСб: викторина и разбор ошибок\nВс: отдых",
 "exif": "🖼 EXIF фото\n\nОтправь снимок как файл: скрепка → Файл (не «Фото»). "
   "Бот покажет камеру, дату съёмки и GPS, если они есть.\nTelegram удаляет метаданные из обычных фото.",
 "cmds": "📟 Команды\n\n"
   "Поиск: /find /page /gloss /wiki /code\n"
   "Гео: /coords /geocode /fmt /maps /dist /mid /dest /conv\n"
   "Солнце и время: /sunpos /sunpath /shadowtime /shadow /sun /wx /time /ts\n"
   "Сеть: /dork /domain /subs /ip /rev /archive /unshorten /headers /robots\n"
   "Утилиты: /hash /hashid /b64 /unb64 /rot13 /caesar /hex /unhex /urlenc /urldec\n"
   "/defang /refang /extract /snowflake /script\n"
   "Заметки: /note /notes /nfind /delnote /clearnotes /export /backup\n"
   "Прочее: /quiz /id /about /menu\n\n"
   "Можно просто прислать координаты, ссылку, домен или IP: бот предложит действия.",
 "ethics": "⚖️ Этика\nТолько законный сбор открытых данных. "
   "Не используй для слежки, травли и доксинга. Уважай приватность людей.",
}

PAGE_KEYS = ["geocheck", "chronocheck", "imgcheck", "vidcheck", "aicheck", "evidence", "cycle",
             "bias", "opsec", "interview", "source", "report", "train"]

RCATS = [("gen", "🔎 Общее OSINT"), ("geo", "🌍 Карты и места"), ("sat", "🛰 Снимки и погода"),
         ("img", "🖼 Фото и видео"), ("web", "🌐 Домены и сети"), ("trans", "✈️ Транспорт"),
         ("fact", "📰 Факт-чекинг"), ("corp", "🏢 Компании"), ("data", "📊 Данные и события"),
         ("crypto", "₿ Блокчейн"), ("tools", "🧰 Программы"), ("learn", "🎓 Обучение")]

# (категория, название, ссылка, описание, теги для поиска)
RES = [
 ("gen", "OSINT Framework", "https://osintframework.com", "каталог инструментов по категориям", "каталог framework инструменты tools"),
 ("gen", "Bellingcat Toolkit", "https://bellingcat.gitbook.io/toolkit", "набор инструментов для расследований", "беллингкэт toolkit расследования"),
 ("gen", "Awesome OSINT", "https://github.com/jivoi/awesome-osint", "большой список ресурсов на GitHub", "список github awesome"),
 ("gen", "Google Hacking Database", "https://www.exploit-db.com/google-hacking-database", "база поисковых запросов (dorks)", "dork дорки google поиск"),
 ("gen", "Wikidata", "https://www.wikidata.org", "структурированные данные о местах и организациях", "викидата база данных wiki"),
 ("gen", "Wayback Machine", "https://web.archive.org", "архив веб-страниц", "архив wayback страницы история"),
 ("gen", "archive.today", "https://archive.ph", "быстрые снимки страниц", "архив снимок страницы"),
 ("gen", "Google Scholar", "https://scholar.google.com", "научные публикации", "наука статьи исследования scholar"),
 ("geo", "OpenStreetMap", "https://www.openstreetmap.org", "открытая карта мира", "карта osm map"),
 ("geo", "Overpass Turbo", "https://overpass-turbo.eu", "поиск объектов по тегам OSM", "overpass объекты поиск запросы osm"),
 ("geo", "OSM Map Features", "https://wiki.openstreetmap.org/wiki/Map_features", "справочник тегов OSM для запросов", "теги osm справочник overpass"),
 ("geo", "Mapillary", "https://www.mapillary.com/app", "уличные фото от пользователей", "улицы фото панорамы street"),
 ("geo", "Wikimapia", "https://wikimapia.org", "карта с описаниями объектов", "объекты описания карта"),
 ("geo", "SunCalc", "https://www.suncalc.org", "положение Солнца и тени", "солнце тень время sun shadow"),
 ("geo", "PeakVisor", "https://peakvisor.com", "определение гор и вершин", "горы вершины рельеф"),
 ("geo", "OpenInfraMap", "https://openinframap.org", "энергосети и инфраструктура", "электросети линии инфраструктура"),
 ("geo", "OpenRailwayMap", "https://www.openrailwaymap.org", "железные дороги мира", "железная дорога поезда rail"),
 ("geo", "OpenSeaMap", "https://map.openseamap.org", "морская карта", "море порты маяки sea"),
 ("geo", "Яндекс Карты", "https://yandex.com/maps", "карты и панорамы (СНГ)", "карты панорамы россия снг"),
 ("geo", "2GIS", "https://2gis.com", "подробные карты городов", "карты города организации"),
 ("geo", "Mapcarta", "https://mapcarta.com", "обзор места и объектов рядом", "карта места рядом"),
 ("geo", "GeoNames", "https://www.geonames.org", "база географических названий", "названия места база геоимена"),
 ("geo", "Geofabrik", "https://download.geofabrik.de", "выгрузки данных OSM по регионам", "osm данные выгрузка скачать"),
 ("sat", "Copernicus Browser", "https://browser.dataspace.copernicus.eu", "снимки Sentinel", "sentinel спутник снимки copernicus"),
 ("sat", "Sentinel Hub EO Browser", "https://apps.sentinel-hub.com/eo-browser/", "анализ спутниковых снимков", "sentinel спутник снимки eo"),
 ("sat", "Sentinel Playground", "https://apps.sentinel-hub.com/sentinel-playground/", "быстрый просмотр снимков Sentinel", "sentinel спутник снимки"),
 ("sat", "NASA Worldview", "https://worldview.earthdata.nasa.gov", "ежедневные снимки Земли", "nasa спутник снимки"),
 ("sat", "NASA FIRMS", "https://firms.modaps.eosdis.nasa.gov/map/", "карта пожаров и термоточек", "пожар огонь fire термоаномалии"),
 ("sat", "USGS EarthExplorer", "https://earthexplorer.usgs.gov", "архив снимков Landsat и др.", "landsat снимки архив usgs"),
 ("sat", "Google Earth", "https://earth.google.com/web/", "спутниковые снимки и история", "спутник снимки earth история"),
 ("sat", "Zoom Earth", "https://zoom.earth", "свежие спутниковые снимки и погода", "спутник погода живые"),
 ("sat", "Windy", "https://www.windy.com", "погода, ветер, облачность", "погода ветер облака weather"),
 ("sat", "Open-Meteo", "https://open-meteo.com", "открытые данные о погоде", "погода данные api"),
 ("sat", "Meteostat", "https://meteostat.net", "история погоды по станциям", "погода история станции"),
 ("sat", "Historic Aerials", "https://www.historicaerials.com", "исторические аэроснимки (США)", "история аэрофотосъёмка старые снимки"),
 ("sat", "Old Maps Online", "https://www.oldmapsonline.org", "старые карты разных эпох", "старые карты история"),
 ("sat", "David Rumsey Map Collection", "https://www.davidrumsey.com", "коллекция исторических карт", "старые карты история"),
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
 ("web", "Wappalyzer", "https://www.wappalyzer.com", "определение технологий сайта", "технологии cms сайт стек"),
 ("web", "Netcraft Site Report", "https://sitereport.netcraft.com", "отчёт о сайте и хостинге", "сайт хостинг отчёт"),
 ("web", "SecurityHeaders", "https://securityheaders.com", "проверка заголовков безопасности", "заголовки безопасность headers"),
 ("web", "SecurityTrails", "https://securitytrails.com", "история DNS и поддомены", "dns история поддомены"),
 ("web", "Robtex", "https://www.robtex.com", "связи доменов, IP и сетей", "dns ip связи сеть"),
 ("web", "Hurricane Electric BGP", "https://bgp.he.net", "сети, ASN, префиксы", "bgp asn сеть префиксы провайдер"),
 ("web", "GreyNoise Visualizer", "https://viz.greynoise.io", "шумовой трафик и сканеры по IP", "ip сканеры шум репутация"),
 ("trans", "Flightradar24", "https://www.flightradar24.com", "самолёты в реальном времени", "самолёты рейсы авиа flights aircraft"),
 ("trans", "ADS-B Exchange", "https://globe.adsbexchange.com", "самолёты без фильтрации", "самолёты adsb авиа"),
 ("trans", "FlightAware", "https://flightaware.com", "рейсы и история полётов", "рейсы история авиа"),
 ("trans", "OpenSky Network", "https://opensky-network.org", "открытые данные ADS-B", "самолёты данные adsb"),
 ("trans", "Planespotters", "https://www.planespotters.net", "база бортов и фото самолётов", "борт самолёт регистрация"),
 ("trans", "MarineTraffic", "https://www.marinetraffic.com", "суда в реальном времени", "суда корабли порты vessels ships"),
 ("trans", "VesselFinder", "https://www.vesselfinder.com", "поиск судов и портов", "суда корабли ais"),
 ("trans", "Global Fishing Watch", "https://globalfishingwatch.org/map", "рыболовные суда и активность в море", "суда рыболовство море"),
 ("fact", "Google Fact Check Explorer", "https://toolbox.google.com/factcheck/explorer", "поиск по проверкам фактов", "факт проверка fake фейк"),
 ("fact", "Snopes", "https://www.snopes.com", "разбор слухов и фейков", "фейк слухи проверка"),
 ("fact", "Reuters Fact Check", "https://www.reuters.com/fact-check/", "проверки от Reuters", "фейк проверка новости"),
 ("fact", "AFP Fact Check", "https://factcheck.afp.com", "проверки от AFP", "фейк проверка новости"),
 ("fact", "StopFake", "https://www.stopfake.org", "разбор дезинформации", "фейк дезинформация проверка"),
 ("fact", "EUvsDisinfo", "https://euvsdisinfo.eu", "база дезинформационных кейсов", "дезинформация пропаганда"),
 ("fact", "FactCheck.org", "https://www.factcheck.org", "проверка политических заявлений (США)", "фейк проверка политика"),
 ("fact", "Full Fact", "https://fullfact.org", "проверка фактов (Великобритания)", "фейк проверка"),
 ("fact", "Lead Stories", "https://leadstories.com", "проверка вирусных историй", "фейк вирусные проверка"),
 ("fact", "IFCN Signatories", "https://ifcncodeofprinciples.poynter.org", "список проверенных факт-чекеров", "факт проверка организации"),
 ("fact", "Bellingcat", "https://www.bellingcat.com", "расследования и методики", "расследования методики кейсы"),
 ("corp", "OpenCorporates", "https://opencorporates.com", "реестр компаний мира", "компании реестр юрлица бизнес"),
 ("corp", "OCCRP Aleph", "https://aleph.occrp.org", "документы и данные расследований", "документы данные утечки расследования"),
 ("corp", "ICIJ Offshore Leaks", "https://offshoreleaks.icij.org", "база офшорных структур", "офшоры компании утечки"),
 ("corp", "OpenSanctions", "https://www.opensanctions.org", "открытые санкционные списки", "санкции списки компании"),
 ("corp", "DocumentCloud", "https://www.documentcloud.org", "публичные документы журналистов", "документы журналистика pdf"),
 ("corp", "SEC EDGAR", "https://www.sec.gov/edgar/search/", "отчётность компаний США", "отчёты компании сша sec финансы"),
 ("corp", "Companies House (UK)", "https://find-and-update.company-information.service.gov.uk", "реестр компаний Великобритании", "компании реестр британия uk"),
 ("data", "GDELT Project", "https://www.gdeltproject.org", "глобальная база новостей и событий", "новости события данные gdelt"),
 ("data", "ACLED", "https://acleddata.com", "данные о конфликтах и протестах", "конфликты протесты данные события"),
 ("data", "Our World in Data", "https://ourworldindata.org", "данные и графики по миру", "данные статистика графики"),
 ("data", "World Bank Open Data", "https://data.worldbank.org", "экономические показатели стран", "данные экономика статистика"),
 ("data", "UN Data", "https://data.un.org", "статистика ООН", "данные статистика оон"),
 ("data", "Eurostat", "https://ec.europa.eu/eurostat", "статистика Евросоюза", "данные статистика европа"),
 ("data", "Google Dataset Search", "https://datasetsearch.research.google.com", "поиск наборов данных", "данные датасеты поиск"),
 ("data", "Kaggle Datasets", "https://www.kaggle.com/datasets", "открытые наборы данных", "данные датасеты kaggle"),
 ("crypto", "Etherscan", "https://etherscan.io", "обозреватель блокчейна Ethereum", "ethereum эфир транзакции блокчейн"),
 ("crypto", "Blockchair", "https://blockchair.com", "обозреватель многих блокчейнов", "биткоин блокчейн транзакции"),
 ("crypto", "mempool.space", "https://mempool.space", "обозреватель Bitcoin", "биткоин транзакции блокчейн"),
 ("crypto", "Blockchain Explorer", "https://www.blockchain.com/explorer", "обозреватель Bitcoin и др.", "биткоин блокчейн"),
 ("crypto", "DefiLlama", "https://defillama.com", "аналитика DeFi-протоколов", "defi аналитика протоколы"),
 ("tools", "CyberChef", "https://gchq.github.io/CyberChef/", "преобразование и анализ данных в браузере", "кодирование декодирование base64 хэш"),
 ("tools", "ExifTool", "https://exiftool.org", "чтение метаданных любых файлов", "exif метаданные файлы"),
 ("tools", "QGIS", "https://qgis.org", "бесплатная геоинформационная система", "карты gis геоданные"),
 ("tools", "yt-dlp", "https://github.com/yt-dlp/yt-dlp", "скачивание видео для анализа", "видео скачать загрузка"),
 ("tools", "FFmpeg", "https://ffmpeg.org", "обработка видео и кадров", "видео кадры конвертер"),
 ("tools", "ArchiveBox", "https://archivebox.io", "собственный архив веб-страниц", "архив сохранить страницы"),
 ("tools", "Maltego", "https://www.maltego.com", "граф связей между сущностями", "граф связи анализ"),
 ("tools", "SpiderFoot", "https://www.spiderfoot.net", "автоматизация сбора данных", "автоматизация сбор домен ip"),
 ("tools", "Recon-ng", "https://github.com/lanmaster53/recon-ng", "фреймворк для разведки", "фреймворк разведка"),
 ("tools", "Obsidian", "https://obsidian.md", "заметки и связи между ними", "заметки журнал"),
 ("learn", "Bellingcat Guides", "https://www.bellingcat.com/resources/", "руководства и кейсы", "обучение гайды уроки"),
 ("learn", "Verification Handbook", "https://verificationhandbook.com", "руководство по проверке информации", "проверка обучение руководство"),
 ("learn", "First Draft", "https://firstdraftnews.org", "материалы по проверке и дезинформации", "обучение проверка дезинформация"),
 ("learn", "DFRLab", "https://dfrlab.org", "расследования и методики", "расследования методики"),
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
 "Азимут": "Угол направления от севера по часовой стрелке: 0° север, 90° восток.",
 "UTM": "Система плоских координат в метрах по зонам шириной 6° долготы.",
 "Geohash": "Короткий код участка карты: чем длиннее, тем точнее.",
 "Plus Code": "Открытый код места из букв и цифр, например 8FVC9G8F+6X.",
 "Snowflake ID": "Числовой идентификатор с зашитым временем создания (X, Discord).",
 "ADS-B": "Сигнал самолёта с его позицией и высотой, открытые данные для карт полётов.",
 "AIS": "Система автоматической идентификации судов, данные для карт судоходства.",
 "ELA": "Анализ уровня ошибок при сжатии: помогает заметить правки на изображении.",
 "Солнечный полдень": "Момент, когда Солнце достигает максимальной высоты в данном месте.",
}

TOOLS_IDX = [
 ("coords", "Конвертер координат DMS и десятичных", "координаты широта долгота gps dms convert"),
 ("geocode", "Название места → координаты", "адрес геокодинг поиск места address"),
 ("fmt", "Координаты в UTM, Geohash, Plus Code и др.", "utm geohash pluscode формат координат"),
 ("maps", "Ссылки на карты и снимки для точки", "карты ссылки снимки точка"),
 ("dist", "Расстояние и азимут между точками", "расстояние distance bearing азимут"),
 ("mid", "Середина между двумя точками", "середина центр midpoint"),
 ("dest", "Точка по азимуту и расстоянию", "направление destination"),
 ("conv", "Единицы длины и скорости", "км мили футы узлы конвертер единицы"),
 ("sunpos", "Азимут и высота Солнца в нужный момент", "солнце азимут высота тень время"),
 ("sunpath", "Путь Солнца по часам за день", "солнце восход закат путь"),
 ("shadowtime", "Когда Солнце давало такую тень", "тень время хронолокация высота"),
 ("shadow", "Высота Солнца по длине тени", "тень солнце высота sun elevation"),
 ("sun", "Восход, закат, солнечный полдень (API)", "восход закат sunrise sunset полдень"),
 ("wx", "Погода в прошлом по месту и дате", "погода weather история дождь облачность"),
 ("time", "Часовые пояса и перевод в UTC", "время timezone utc"),
 ("ts", "Unix-время в дату", "unix timestamp время"),
 ("script", "Определить алфавит и язык по тексту", "алфавит язык вывески письменность кириллица"),
 ("code", "Страна по домену .xx или коду телефона", "страна домен tld код телефона"),
 ("dork", "Поисковые запросы для домена", "dork google поиск site filetype"),
 ("domain", "RDAP, DNS и ссылки по домену", "whois dns домен регистратор"),
 ("subs", "Поддомены из сертификатов", "поддомены subdomains crt сертификаты"),
 ("ip", "IP: сеть по реестру и ссылки", "ip адрес сеть rdap"),
 ("unshorten", "Раскрыть короткую ссылку и цепочку редиректов", "ссылка короткая редирект bitly"),
 ("headers", "HTTP-заголовки и безопасность сайта", "заголовки сервер безопасность headers"),
 ("robots", "robots.txt и карта сайта", "robots sitemap сайт"),
 ("rev", "Обратный поиск по картинке", "фото картинка reverse image lens tineye"),
 ("archive", "Копии страницы в веб-архиве", "архив wayback сохранить страницу"),
 ("wiki", "Поиск по Википедии", "википедия справка wikipedia"),
 ("gloss", "Глоссарий терминов", "термин определение словарь"),
 ("extract", "Достать ссылки, IP, домены, хэши из текста", "извлечь ссылки ioc текст"),
 ("defang", "Безопасный вид ссылок (hxxp)", "ссылки обезвредить defang"),
 ("hash", "MD5, SHA1, SHA256 текста", "хэш hash md5 sha"),
 ("hashid", "Угадать тип хэша", "хэш тип определить"),
 ("snowflake", "Дата из ID X/Twitter и Discord", "id время дата твит дискорд snowflake"),
 ("caesar", "Шифр Цезаря: все сдвиги", "шифр цезарь сдвиг ctf"),
 ("note", "Журнал заметок", "заметки журнал записать"),
 ("nfind", "Поиск по своим заметкам", "заметки поиск тег"),
 ("backup", "Резервная копия заметок в файл", "заметки резерв копия json"),
 ("quiz", "Викторина по OSINT и геолокации", "викторина тест вопросы обучение"),
]

PROMPTS = {
 "dork": "Отправь домен, например: example.com",
 "domain": "Отправь домен, например: example.com",
 "subs": "Отправь домен, например: example.com (поиск может занять до 30 секунд)",
 "ip": "Отправь публичный IP, например: 8.8.8.8",
 "unshorten": "Отправь ссылку (https://...). Покажу цепочку редиректов.",
 "headers": "Отправь ссылку или домен. Покажу HTTP-заголовки.",
 "robots": "Отправь домен, например: example.com",
 "rev": "Отправь прямую ссылку на картинку (https://...jpg)",
 "archive": "Отправь ссылку на страницу (https://...)",
 "wiki": "Отправь запрос для поиска в Википедии",
 "find": "Отправь слово или фразу. Найду ресурсы, страницы, термины и команды бота, а также дам ссылки для поиска в сети.",
 "gloss": "Отправь термин (например: OSINT) или слово «список»",
 "code": "Отправь домен страны (.br), код телефона (+49) или название страны",
 "coords": "Отправь координаты:\n48.8584, 2.2945\nили 48°51'30\"N 2°17'40\"E",
 "geocode": "Отправь название места или адрес, например: Эйфелева башня Париж",
 "fmt": "Отправь координаты: 48.8584 2.2945",
 "maps": "Отправь координаты: 48.8584 2.2945",
 "dist": "Отправь 4 числа: lat1 lon1 lat2 lon2\nПример: 48.8584 2.2945 51.5007 -0.1246",
 "mid": "Отправь 4 числа: lat1 lon1 lat2 lon2",
 "dest": "Отправь: lat lon азимут км\nПример: 48.8584 2.2945 90 10",
 "conv": "Отправь: число единица единица\nПример: 10 km mi\nЕдиницы: m km mi ft yd nmi in, kn kmh mph ms",
 "sunpos": "Отправь: lat lon [дата] [время UTC]\nПример: 48.8584 2.2945 2024-05-01 14:30\nБез даты покажу сейчас.",
 "sunpath": "Отправь: lat lon [дата]\nПример: 48.8584 2.2945 2024-05-01",
 "shadowtime": "Отправь: lat lon дата высота_объекта длина_тени\nПример: 48.8584 2.2945 2024-05-01 1.8 2.5",
 "shadow": "Отправь: высота_объекта длина_тени (в одних единицах)\nПример: 1.8 2.5",
 "sun": "Отправь: lat lon [дата]\nПример: 48.8584 2.2945 2024-05-01",
 "wx": "Отправь: lat lon дата [час UTC]\nПример: 48.8584 2.2945 2024-05-01 14",
 "time": "Отправь зону или зону + дату:\nEurope/Moscow\nAsia/Tashkent 2024-05-01 14:30",
 "ts": "Отправь unix-время, например: 1700000000",
 "script": "Отправь текст с вывески или надписи. Определю алфавиты и подскажу языки.",
 "hash": "Отправь текст для хэширования",
 "hashid": "Отправь хэш, определю возможный тип",
 "snowflake": "Отправь числовой ID (X/Twitter или Discord)",
 "b64": "Отправь текст для кодирования в base64",
 "unb64": "Отправь строку base64",
 "rot13": "Отправь текст для ROT13",
 "caesar": "Отправь текст, покажу все 25 сдвигов (латиница)",
 "hex": "Отправь текст для перевода в hex",
 "unhex": "Отправь hex-строку",
 "urlenc": "Отправь текст для URL-кодирования",
 "urldec": "Отправь URL-кодированную строку",
 "defang": "Отправь текст со ссылками. Заменю на безопасный вид (hxxp, [.])",
 "refang": "Отправь обезвреженный текст, верну обычные ссылки",
 "extract": "Отправь текст. Достану ссылки, IP-адреса, домены и хэши",
 "note": "Отправь текст заметки (можно с тегами #тег)",
 "nfind": "Отправь слово или тег для поиска по заметкам",
 "delnote": "Отправь номер заметки, например: 2",
}

CATS = {
 "osint": [("🔍 Dorks", "t:dork"), ("🌐 Домен", "t:domain"), ("🧬 Поддомены", "t:subs"),
           ("🛰 IP", "t:ip"), ("🔗 Раскрыть ссылку", "t:unshorten"), ("🧾 Заголовки", "t:headers"),
           ("🤖 robots.txt", "t:robots"), ("🔁 Поиск по фото", "t:rev"),
           ("🗄 Архив страницы", "t:archive"), ("📖 Википедия", "t:wiki"),
           ("📰 Факт-чекинг", "r:fact")],
 "geoint": [("📍 Координаты", "t:coords"), ("🗺 Место → координаты", "t:geocode"),
            ("📐 Форматы", "t:fmt"), ("🔗 Карты и снимки", "t:maps"),
            ("🧭 Солнце: азимут", "t:sunpos"), ("🌄 Путь Солнца", "t:sunpath"),
            ("🕒 Время по тени", "t:shadowtime"), ("☀️ Высота по тени", "t:shadow"),
            ("🌅 Восход/закат", "t:sun"), ("🌦 Погода в прошлом", "t:wx"),
            ("🕰 Часовые пояса", "t:time"), ("🔤 Алфавит надписи", "t:script"),
            ("🖼 EXIF фото", "p:exif"), ("🧮 Расчёты", "c:geocalc"),
            ("🌍 Карты и места", "r:geo"), ("🛰 Снимки и погода", "r:sat"),
            ("✅ Чек-лист", "p:geocheck"), ("🕒 Хронолокация", "p:chronocheck")],
 "geocalc": [("📏 Расстояние", "t:dist"), ("🎯 Середина", "t:mid"),
             ("🧭 Точка по азимуту", "t:dest"), ("📎 Единицы", "t:conv")],
 "humint": [("📊 Оценка источника", "p:source"), ("🎤 Интервью", "p:interview"),
            ("📝 Шаблон отчёта", "p:report"), ("🧠 Искажения", "p:bias"),
            ("📓 Журнал", "c:notes")],
 "method": [("✅ Геолокация", "p:geocheck"), ("🕒 Хронолокация", "p:chronocheck"),
            ("🖼 Проверка фото", "p:imgcheck"), ("🎬 Проверка видео", "p:vidcheck"),
            ("🤖 Признаки ИИ", "p:aicheck"), ("🗂 Доказательства", "p:evidence"),
            ("🧭 Цикл расследования", "p:cycle"), ("🧠 Искажения", "p:bias"),
            ("🛡 Безопасность", "p:opsec"), ("📊 Источник", "p:source"),
            ("📝 Отчёт", "p:report")],
 "res": [("🔎 Найти ресурс", "t:find")] + [(lb, "r:" + k) for k, lb in RCATS],
 "learn": [("📚 Ресурсы для учёбы", "r:learn"), ("🎯 Викторина", "z:start"),
           ("📖 Глоссарий", "t:gloss"), ("🧭 Цикл расследования", "p:cycle"),
           ("🧠 Искажения", "p:bias"), ("🗓 План тренировки", "p:train")],
 "utils": [("#️⃣ Хэши", "t:hash"), ("❓ Тип хэша", "t:hashid"), ("🔤 Base64 →", "t:b64"),
           ("🔡 Base64 ←", "t:unb64"), ("🔄 ROT13", "t:rot13"), ("🏛 Цезарь", "t:caesar"),
           ("🔢 Hex →", "t:hex"), ("🔣 Hex ←", "t:unhex"), ("🔗 URL encode", "t:urlenc"),
           ("🔗 URL decode", "t:urldec"), ("🧪 Достать IOC", "t:extract"),
           ("🔒 Defang", "t:defang"), ("🔓 Refang", "t:refang"), ("⏱ Unix-время", "t:ts"),
           ("🐦 Snowflake ID", "t:snowflake"), ("🌐 Страна по коду", "t:code")],
 "notes": [("➕ Добавить", "t:note"), ("📖 Мои заметки", "t:notes"),
           ("🔎 Поиск", "t:nfind"), ("📤 Экспорт .txt", "t:exportnotes"),
           ("💾 Резерв .json", "t:backup"), ("🗑 Удалить №", "t:delnote"),
           ("🧹 Очистить всё", "t:clearnotes")],
}

DIRECT = {"notes": "notes", "exportnotes": "export", "backup": "backup", "clearnotes": "clearnotes"}

# ================= МЕНЮ =================
def main_kb():
    return M([
      [B("🔎 OSINT", callback_data="c:osint"), B("🌍 GEOINT", callback_data="c:geoint")],
      [B("🧠 HUMINT", callback_data="c:humint"), B("📚 Методология", callback_data="c:method")],
      [B("🔍 Поиск", callback_data="t:find"), B("🌐 Ресурсы", callback_data="c:res")],
      [B("🛠 Утилиты", callback_data="c:utils"), B("📝 Заметки", callback_data="c:notes")],
      [B("🎓 Обучение", callback_data="c:learn"), B("🎯 Викторина", callback_data="z:start")],
      [B("📟 Команды", callback_data="p:cmds"), B("⚖️ Этика", callback_data="p:ethics")],
    ])


def cat_kb(key):
    items = CATS.get(key, [])
    rows = [[B(lb, callback_data=d) for lb, d in items[i:i + 2]] for i in range(0, len(items), 2)]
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
    head = label + "\n\n"
    foot = "\n\nАдреса и условия сайтов могут меняться."
    parts = []
    total = len(head) + len(foot)
    for cat, n, url, d, _ in RES:
        if cat != key:
            continue
        item = "• " + n + " — " + d + "\n" + url
        if total + len(item) + 2 > 3800:
            parts.append("… остальное ищи через /find")
            break
        parts.append(item)
        total += len(item) + 2
    return head + "\n\n".join(parts) + foot


async def say_to(msg, text):
    text = text or "(пусто)"
    for i in range(0, len(text), 3900):
        await msg.reply_text(text[i:i + 3900], disable_web_page_preview=True)


async def say(u, text):
    await say_to(u.message, text)


async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    c.user_data.pop("wait", None)
    await u.message.reply_text(
        "Привет! Я помощник по OSINT и GEOINT.\n"
        "Пришли координаты, ссылку, домен или IP, и я предложу действия. "
        "Или выбери раздел:", reply_markup=main_kb())


async def help_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    await say(u, TOPICS["cmds"])


async def id_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    await say(u, "Твой Telegram ID: " + str(u.effective_user.id)
              + "\nЧтобы закрыть бота от посторонних, задай на хостинге переменную ALLOWED_USERS с этим числом.")


async def about_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    up = int(time.time() - START_TIME)
    await say(u, "🤖 OSINT/GEOINT помощник v" + VERSION + "\n"
              "Работает: " + str(up // 3600) + " ч " + str(up % 3600 // 60) + " мин\n"
              "Ресурсов в каталоге: " + str(len(RES)) + "\nЗакрытый доступ: " + ("да" if ALLOWED else "нет"))


async def page_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    key = c.args[0].lower() if c.args else ""
    if key in PAGE_KEYS:
        await say(u, TOPICS[key])
    else:
        await say(u, "Доступные страницы:\n" + ", ".join(PAGE_KEYS) + "\n\nПример: /page geocheck")


async def run_cmd(q, c, name, args):
    fu = SimpleNamespace(message=q.message, effective_chat=q.message.chat, effective_user=q.from_user)
    fc = SimpleNamespace(args=args, user_data=c.user_data)
    await COMMANDS[name](fu, fc)


async def button(u: Update, c: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query
    await q.answer()
    kind, _, key = q.data.partition(":")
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
    elif kind == "z":
        await quiz_step(q, c, key)
    elif kind == "q":
        parts = key.split(":")
        if len(parts) == 3 and parts[0] in ("fmt", "maps", "sun", "sunpos"):
            await run_cmd(q, c, parts[0], [parts[1], parts[2]])
    elif kind == "u":
        arg = c.user_data.get("arg")
        if arg and key in COMMANDS:
            await run_cmd(q, c, key, [arg])
        else:
            await q.message.reply_text("Пришли ссылку или домен ещё раз.")
    elif kind == "t":
        if key in DIRECT:
            await run_cmd(q, c, DIRECT[key], [])
            return
        c.user_data["wait"] = key
        txt = PROMPTS[key] + "\n\nМожно отправлять несколько раз подряд."
        await show(q, txt, back_kb("t:" + key))


# ================= СЕТЬ =================
UA = {"User-Agent": "osint-helper-bot/" + VERSION + " (telegram bot)"}
_CACHE = {}


async def jget(url, params=None, timeout=12, headers=None):
    key = (url, tuple(sorted((params or {}).items())))
    now = time.time()
    hit = _CACHE.get(key)
    if hit and now - hit[0] < 600:
        return hit[1]
    h = dict(UA)
    if headers:
        h.update(headers)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=h) as cl:
        r = await cl.get(url, params=params)
        r.raise_for_status()
        data = r.json()
    if len(_CACHE) > 300:
        _CACHE.clear()
    _CACHE[key] = (now, data)
    return data


def host_is_public(host):
    try:
        infos = socket.getaddrinfo(host, None)
    except Exception:
        return False
    if not infos:
        return False
    for i in infos:
        try:
            if not ipaddress.ip_address(i[4][0]).is_global:
                return False
        except ValueError:
            return False
    return True


async def guarded_get(url, want_body=False, max_bytes=6000, max_hops=8):
    """Безопасный запрос: только публичные адреса, ручное следование редиректам."""
    loop = asyncio.get_running_loop()
    hops = []
    cur = url
    async with httpx.AsyncClient(timeout=10, follow_redirects=False, headers=UA) as cl:
        for _ in range(max_hops):
            p = urlparse(cur)
            if p.scheme not in ("http", "https") or not p.hostname:
                raise ValueError("Некорректная ссылка")
            if p.port not in (None, 80, 443, 8080, 8443):
                raise ValueError("Порт не поддерживается")
            ok = await loop.run_in_executor(None, host_is_public, p.hostname)
            if not ok:
                raise ValueError("Адрес недоступен или не публичный")
            async with cl.stream("GET", cur) as r:
                hops.append((r.status_code, cur))
                loc = r.headers.get("location")
                if r.is_redirect and loc:
                    cur = urljoin(cur, loc)
                    continue
                hdr = {k.lower(): v for k, v in r.headers.items()}
                body = b""
                if want_body:
                    async for chunk in r.aiter_bytes():
                        body += chunk
                        if len(body) >= max_bytes:
                            break
                return hops, hdr, body
    return hops, {}, b""


async def addr(lat, lon):
    try:
        p = {"lat": lat, "lon": lon, "format": "jsonv2", "accept-language": "ru", "zoom": 16}
        j = await jget("https://nominatim.openstreetmap.org/reverse", p, timeout=6)
        return j.get("display_name")
    except Exception:
        return None


# ================= ГЕОДЕЗИЯ (чистая математика) =================
def compass(az):
    names = ["С", "ССВ", "СВ", "ВСВ", "В", "ВЮВ", "ЮВ", "ЮЮВ",
             "Ю", "ЮЮЗ", "ЮЗ", "ЗЮЗ", "З", "ЗСЗ", "СЗ", "ССЗ"]
    return names[int((az + 11.25) // 22.5) % 16]


def to_dms(v, pos, neg):
    a = abs(v)
    d = int(a)
    mi = int((a - d) * 60)
    s = ((a - d) * 60 - mi) * 60
    return str(d) + "°" + str(mi) + "'" + format(s, ".1f") + '"' + (pos if v >= 0 else neg)


def to_ddm(v, pos, neg):
    a = abs(v)
    d = int(a)
    m = (a - d) * 60
    return str(d) + "°" + format(m, ".4f") + "'" + (pos if v >= 0 else neg)


def to_utm(lat, lon):
    if lat < -80 or lat > 84:
        return None
    a = 6378137.0
    f = 1 / 298.257223563
    k0 = 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    zone = int((lon + 180) // 6) + 1
    if 56 <= lat < 64 and 3 <= lon < 12:
        zone = 32
    if 72 <= lat < 84:
        if 0 <= lon < 9:
            zone = 31
        elif 9 <= lon < 21:
            zone = 33
        elif 21 <= lon < 33:
            zone = 35
        elif 33 <= lon < 42:
            zone = 37
    lon0 = radians((zone - 1) * 6 - 180 + 3)
    phi = radians(lat)
    lam = radians(lon)
    n = a / sqrt(1 - e2 * sin(phi) ** 2)
    t = tan(phi) ** 2
    cc = ep2 * cos(phi) ** 2
    aa = cos(phi) * (lam - lon0)
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi
             - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * sin(2 * phi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * sin(4 * phi)
             - (35 * e2 ** 3 / 3072) * sin(6 * phi))
    x = k0 * n * (aa + (1 - t + cc) * aa ** 3 / 6
                  + (5 - 18 * t + t ** 2 + 72 * cc - 58 * ep2) * aa ** 5 / 120) + 500000
    y = k0 * (m + n * tan(phi) * (aa ** 2 / 2 + (5 - t + 9 * cc + 4 * cc ** 2) * aa ** 4 / 24
              + (61 - 58 * t + t ** 2 + 600 * cc - 330 * ep2) * aa ** 6 / 720))
    if lat < 0:
        y += 10000000
    band = "CDEFGHJKLMNPQRSTUVWX"[min(19, max(0, int((lat + 80) // 8)))]
    return zone, band, x, y


_B32 = "0123456789bcdefghjkmnpqrstuvwxyz"


def geohash_enc(lat, lon, prec=9):
    lat_i = [-90.0, 90.0]
    lon_i = [-180.0, 180.0]
    bits = [16, 8, 4, 2, 1]
    bit = 0
    ch = 0
    even = True
    out = ""
    while len(out) < prec:
        if even:
            mid = (lon_i[0] + lon_i[1]) / 2
            if lon > mid:
                ch |= bits[bit]
                lon_i[0] = mid
            else:
                lon_i[1] = mid
        else:
            mid = (lat_i[0] + lat_i[1]) / 2
            if lat > mid:
                ch |= bits[bit]
                lat_i[0] = mid
            else:
                lat_i[1] = mid
        even = not even
        if bit < 4:
            bit += 1
        else:
            out += _B32[ch]
            bit = 0
            ch = 0
    return out


_PC = "23456789CFGHJMPQRVWX"


def pluscode(lat, lon):
    lat = min(max(lat, -90.0), 90.0 - 1e-9) + 90.0
    lon = (lon + 180.0) % 360.0
    code = ""
    lat_res = 20.0
    lon_res = 20.0
    for i in range(5):
        li = int(lat // lat_res)
        oi = int(lon // lon_res)
        lat -= li * lat_res
        lon -= oi * lon_res
        code += _PC[min(li, 19)] + _PC[min(oi, 19)]
        lat_res /= 20.0
        lon_res /= 20.0
        if i == 3:
            code += "+"
    return code


def midpoint(a, b, x, y):
    p1, p2, l1, l2 = radians(a), radians(x), radians(b), radians(y)
    bx = cos(p2) * cos(l2 - l1)
    by = cos(p2) * sin(l2 - l1)
    pm = atan2(sin(p1) + sin(p2), sqrt((cos(p1) + bx) ** 2 + by ** 2))
    lm = l1 + atan2(by, cos(p1) + bx)
    return degrees(pm), (degrees(lm) + 540) % 360 - 180


def sun_pos(lat, lon, dt):
    """Положение Солнца (алгоритм NOAA). dt: время UTC. Возвращает (азимут, высота) в градусах."""
    y = dt.year
    m = dt.month
    d = dt.day + (dt.hour + dt.minute / 60 + dt.second / 3600) / 24
    if m <= 2:
        y -= 1
        m += 12
    a_ = y // 100
    b_ = 2 - a_ + a_ // 4
    jd = int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b_ - 1524.5
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
    ma = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c_ = (sin(radians(ma)) * (1.914602 - t * (0.004817 + 0.000014 * t))
          + sin(radians(2 * ma)) * (0.019993 - 0.000101 * t) + sin(radians(3 * ma)) * 0.000289)
    true_long = l0 + c_
    omega = 125.04 - 1934.136 * t
    lam = true_long - 0.00569 - 0.00478 * sin(radians(omega))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * cos(radians(omega))
    decl = degrees(asin(sin(radians(eps)) * sin(radians(lam))))
    yy = tan(radians(eps / 2)) ** 2
    eqt = 4 * degrees(yy * sin(2 * radians(l0)) - 2 * e * sin(radians(ma))
                      + 4 * e * yy * sin(radians(ma)) * cos(2 * radians(l0))
                      - 0.5 * yy * yy * sin(4 * radians(l0)) - 1.25 * e * e * sin(2 * radians(ma)))
    minutes = dt.hour * 60 + dt.minute + dt.second / 60
    tst = (minutes + eqt + 4 * lon) % 1440
    ha = tst / 4 - 180
    if ha < -180:
        ha += 360
    cz = sin(radians(lat)) * sin(radians(decl)) + cos(radians(lat)) * cos(radians(decl)) * cos(radians(ha))
    cz = max(-1.0, min(1.0, cz))
    zen = degrees(acos(cz))
    el = 90 - zen
    sz = sin(radians(zen))
    if abs(sz) < 1e-9 or abs(cos(radians(lat))) < 1e-9:
        az = 180.0
    else:
        ca = (sin(radians(lat)) * cz - sin(radians(decl))) / (cos(radians(lat)) * sz)
        ca = max(-1.0, min(1.0, ca))
        az = degrees(acos(ca))
        if ha > 0:
            az = (az + 180) % 360
        else:
            az = (540 - az) % 360
    return az, el


def find_el_times(lat, lon, day, target):
    """Моменты (UTC) пересечения высотой Солнца уровня target в течение суток."""
    base = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    res = []
    prev = None
    for mi in range(0, 1441):
        t = base + timedelta(minutes=mi)
        az, el = sun_pos(lat, lon, t)
        if prev is not None and (prev[1] - target) * (el - target) < 0:
            frac = (target - prev[1]) / (el - prev[1])
            tm = prev[0] + timedelta(seconds=60 * frac)
            res.append((tm, prev[2] + (az - prev[2]) * frac if abs(az - prev[2]) < 180 else az))
        prev = (t, el, az)
    return res


def pos_text(lat, lon, dt):
    az, el = sun_pos(lat, lon, dt)
    out = ["🧭 Солнце · " + dt.strftime("%Y-%m-%d %H:%M") + " UTC",
           format(lat, ".4f") + ", " + format(lon, ".4f"), "",
           "Азимут: " + format(az, ".1f") + "° (" + compass(az) + ")",
           "Высота: " + format(el, ".1f") + "°"]
    if el > 0.5:
        out.append("Тень направлена на: " + format((az + 180) % 360, ".0f") + "° (" + compass(az + 180) + ")")
        out.append("Длина тени / высота предмета: " + format(1 / tan(radians(el)), ".2f"))
    else:
        out.append("Солнце у горизонта или ниже: теней нет.")
    return "\n".join(out)


def fmt_text(lat, lon):
    out = ["📐 Форматы координат", "",
           "Десятичные: " + format(lat, ".6f") + ", " + format(lon, ".6f"),
           "DMS: " + to_dms(lat, "N", "S") + " " + to_dms(lon, "E", "W"),
           "DMM: " + to_ddm(lat, "N", "S") + " " + to_ddm(lon, "E", "W")]
    u = to_utm(lat, lon)
    if u:
        out.append("UTM: " + str(u[0]) + u[1] + " " + str(int(round(u[2]))) + " E " + str(int(round(u[3]))) + " N")
    else:
        out.append("UTM: не определена (полярные районы)")
    out.append("Geohash: " + geohash_enc(lat, lon, 9))
    out.append("Plus Code: " + pluscode(lat, lon))
    out.append("geo-URI: geo:" + format(lat, ".6f") + "," + format(lon, ".6f"))
    return "\n".join(out)


def maps_text(lat, lon):
    la = format(lat, ".6f")
    lo = format(lon, ".6f")
    out = ["🔗 Карты и снимки для точки", "",
           "Google: https://maps.google.com/?q=" + la + "," + lo,
           "OSM: https://www.openstreetmap.org/?mlat=" + la + "&mlon=" + lo + "&zoom=16",
           "Яндекс (спутник): https://yandex.com/maps/?ll=" + lo + "," + la + "&z=17&l=sat",
           "Bing: https://www.bing.com/maps?cp=" + la + "~" + lo + "&lvl=17",
           "Mapillary: https://www.mapillary.com/app/?lat=" + la + "&lng=" + lo + "&z=17",
           "Sentinel EO: https://apps.sentinel-hub.com/eo-browser/?lat=" + la + "&lng=" + lo + "&zoom=14",
           "Wikimapia: https://wikimapia.org/#lang=ru&lat=" + la + "&lon=" + lo + "&z=16",
           "SunCalc: https://www.suncalc.org/#/" + la + "," + lo + ",16/"]
    return "\n".join(out)


# ================= КООРДИНАТЫ: РАЗБОР =================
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


def latlon(args):
    """Возвращает (lat, lon, остальные_аргументы) или None."""
    try:
        la = float(args[0].strip(",;"))
        lo = float(args[1].strip(",;"))
        if -90 <= la <= 90 and -180 <= lo <= 180:
            return la, lo, list(args[2:])
    except Exception:
        pass
    r = parse_coords(" ".join(args))
    if r and -90 <= r[0] <= 90 and -180 <= r[1] <= 180:
        return r[0], r[1], []
    return None


def coord_kb(lat, lon):
    s = format(lat, ".5f") + ":" + format(lon, ".5f")
    return M([[B("📐 Форматы", callback_data="q:fmt:" + s), B("🔗 Карты", callback_data="q:maps:" + s)],
              [B("☀️ Восход/закат", callback_data="q:sun:" + s), B("🧭 Солнце сейчас", callback_data="q:sunpos:" + s)]])


async def send_coords(u, lat, lon):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        await say(u, "Координаты вне допустимого диапазона.")
        return
    a = await addr(lat, lon)
    lines = ["📍 " + format(lat, ".6f") + ", " + format(lon, ".6f"),
             to_dms(lat, "N", "S") + " " + to_dms(lon, "E", "W")]
    if a:
        lines.append("🏠 " + a)
    lines.append("")
    lines.append("Google: https://maps.google.com/?q=" + str(lat) + "," + str(lon))
    lines.append("OSM: https://www.openstreetmap.org/?mlat=" + str(lat) + "&mlon=" + str(lon) + "&zoom=16")
    await u.message.reply_text("\n".join(lines), reply_markup=coord_kb(lat, lon), disable_web_page_preview=True)
    await u.message.reply_location(lat, lon)


# ================= КОМАНДЫ: ГЕО =================
async def coords_cmd(u, c):
    ll = latlon(c.args)
    if not ll:
        await say(u, "Пример: /coords 48.8584, 2.2945\nили /coords 48°51'30\"N 2°17'40\"E")
        return
    await send_coords(u, ll[0], ll[1])


async def fmt_cmd(u, c):
    ll = latlon(c.args)
    if not ll:
        await say(u, "Пример: /fmt 48.8584 2.2945")
        return
    await say(u, fmt_text(ll[0], ll[1]))


async def maps_cmd(u, c):
    ll = latlon(c.args)
    if not ll:
        await say(u, "Пример: /maps 48.8584 2.2945")
        return
    await say(u, maps_text(ll[0], ll[1]))


async def geocode(u, c):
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
        la = float(p["lat"])
        lo = float(p["lon"])
        link = "https://www.openstreetmap.org/?mlat=" + p["lat"] + "&mlon=" + p["lon"] + "&zoom=15"
        out.append(str(i) + ". " + p.get("display_name", "?") + "\n"
                   + format(la, ".5f") + ", " + format(lo, ".5f") + "\n" + link)
    await say(u, "\n\n".join(out))
    await u.message.reply_location(float(js[0]["lat"]), float(js[0]["lon"]))


def four_floats(args):
    try:
        v = [float(x.strip(",;")) for x in args[:4]]
        if len(v) == 4:
            return v
    except Exception:
        pass
    return None


async def dist(u, c):
    v = four_floats(c.args)
    if not v:
        await say(u, "Пример: /dist 48.8584 2.2945 51.5007 -0.1246")
        return
    a, b, x, y = v
    p1, p2, dl = radians(a), radians(x), radians(y - b)
    h = sin((p2 - p1) / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    km = 2 * 6371.0088 * asin(sqrt(h))
    az = (degrees(atan2(sin(dl) * cos(p2),
          cos(p1) * sin(p2) - sin(p1) * cos(p2) * cos(dl))) + 360) % 360
    await say(u, "📏 " + format(km, ".2f") + " км (" + format(km * 0.621371, ".2f") + " миль, "
              + format(km / 1.852, ".2f") + " уз. миль)\n🧭 Азимут: " + format(az, ".1f") + "° (" + compass(az) + ")")


async def mid_cmd(u, c):
    v = four_floats(c.args)
    if not v:
        await say(u, "Пример: /mid 48.8584 2.2945 51.5007 -0.1246")
        return
    la, lo = midpoint(*v)
    await send_coords(u, la, lo)


async def dest(u, c):
    v = four_floats(c.args)
    if not v:
        await say(u, "Пример: /dest 48.8584 2.2945 90 10\n(азимут в градусах, расстояние в км)")
        return
    lat, lon, az, km = v
    d = km / 6371.0088
    br, p1, l1 = radians(az), radians(lat), radians(lon)
    p2 = asin(sin(p1) * cos(d) + cos(p1) * sin(d) * cos(br))
    l2 = l1 + atan2(sin(br) * sin(d) * cos(p1), cos(d) - sin(p1) * sin(p2))
    await send_coords(u, degrees(p2), (degrees(l2) + 540) % 360 - 180)


LEN = {"m": 1.0, "м": 1.0, "km": 1000.0, "км": 1000.0, "mi": 1609.344, "ft": 0.3048, "фут": 0.3048,
       "yd": 0.9144, "nmi": 1852.0, "in": 0.0254}
SPD = {"ms": 1.0, "м/с": 1.0, "kmh": 1 / 3.6, "км/ч": 1 / 3.6, "mph": 0.44704, "kn": 0.514444}


async def conv(u, c):
    try:
        val = float(c.args[0].replace(",", "."))
        a = c.args[1].lower()
        b = c.args[2].lower()
        if a in LEN and b in LEN:
            r = val * LEN[a] / LEN[b]
        elif a in SPD and b in SPD:
            r = val * SPD[a] / SPD[b]
        else:
            raise ValueError("units")
    except Exception:
        await say(u, "Пример: /conv 10 km mi\nДлина: m km mi ft yd nmi in\nСкорость: ms kmh mph kn")
        return
    await say(u, format(val, "g") + " " + a + " = " + format(r, ".6g") + " " + b)


async def shadow(u, c):
    try:
        h, s = float(c.args[0]), float(c.args[1])
        assert h > 0 and s > 0
    except Exception:
        await say(u, "Пример: /shadow 1.8 2.5\n(высота объекта и длина его тени в одних единицах)")
        return
    el = degrees(atan(h / s))
    await say(u, "☀️ Высота Солнца над горизонтом: " + format(el, ".1f") + "°\n"
              "Зенитный угол: " + format(90 - el, ".1f") + "°\n\n"
              "Чтобы узнать, когда Солнце было на такой высоте в нужном месте: /shadowtime")


def parse_day(s):
    return datetime.strptime(s, "%Y-%m-%d")


async def pos_cmd(u, c):
    ll = latlon(c.args)
    if not ll:
        await say(u, "Пример: /sunpos 48.8584 2.2945 2024-05-01 14:30\n(время в UTC; без даты покажу сейчас)")
        return
    lat, lon, rest = ll
    now = datetime.now(timezone.utc)
    try:
        if rest:
            d = parse_day(rest[0])
            hh, mm = (12, 0)
            if len(rest) > 1:
                hh, mm = [int(x) for x in rest[1].split(":")[:2]]
            dt = datetime(d.year, d.month, d.day, hh, mm, tzinfo=timezone.utc)
        else:
            dt = now
    except Exception:
        await say(u, "Формат: дата 2024-05-01 и время 14:30 (UTC)")
        return
    await say(u, pos_text(lat, lon, dt))


async def sunpath(u, c):
    ll = latlon(c.args)
    if not ll:
        await say(u, "Пример: /sunpath 48.8584 2.2945 2024-05-01")
        return
    lat, lon, rest = ll
    try:
        day = parse_day(rest[0]) if rest else datetime.now(timezone.utc)
    except Exception:
        await say(u, "Формат даты: 2024-05-01")
        return
    base = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    out = ["🌄 Путь Солнца · " + base.strftime("%Y-%m-%d") + " (UTC)",
           format(lat, ".4f") + ", " + format(lon, ".4f"), ""]
    best = (-90.0, None)
    for mi in range(0, 1440, 10):
        t = base + timedelta(minutes=mi)
        el = sun_pos(lat, lon, t)[1]
        if el > best[0]:
            best = (el, t)
    rise = find_el_times(lat, lon, base, -0.833)
    if rise:
        out.append("Пересечения горизонта: " + ", ".join(x[0].strftime("%H:%M") for x in rise) + " UTC")
    if best[1] is not None:
        out.append("Максимум высоты ≈ " + format(best[0], ".1f") + "° около " + best[1].strftime("%H:%M") + " UTC")
    out.append("")
    out.append("Час UTC · азимут · высота")
    for h in range(24):
        t = base + timedelta(hours=h)
        az, el = sun_pos(lat, lon, t)
        if el > 0:
            out.append(format(h, "02d") + ":00 · " + format(az, "5.1f") + "° " + compass(az).ljust(3)
                       + " · " + format(el, "5.1f") + "°")
    out.append("")
    out.append("Местное солнечное время ≈ UTC " + format(lon / 15, "+.1f") + " ч (официальный пояс: /time).")
    await say(u, "\n".join(out))


async def shadowtime(u, c):
    ll = latlon(c.args)
    try:
        lat, lon, rest = ll
        day = parse_day(rest[0])
        h = float(rest[1])
        s = float(rest[2])
        assert h > 0 and s > 0
    except Exception:
        await say(u, "Пример: /shadowtime 48.8584 2.2945 2024-05-01 1.8 2.5\n"
                     "(координаты, дата, высота предмета, длина тени в одних единицах)")
        return
    target = degrees(atan(h / s))
    times = find_el_times(lat, lon, day, target)
    out = ["🕒 Когда тень была такой · " + day.strftime("%Y-%m-%d"),
           format(lat, ".4f") + ", " + format(lon, ".4f"),
           "Нужная высота Солнца: " + format(target, ".1f") + "°", ""]
    if not times:
        out.append("В эту дату в этом месте Солнце не достигает такой высоты. "
                   "Проверь координаты, дату и пропорции тени.")
    else:
        for tm, az in times:
            out.append(tm.strftime("%H:%M") + " UTC · Солнце " + format(az, ".0f") + "° (" + compass(az)
                       + "), тень на " + format((az + 180) % 360, ".0f") + "° (" + compass(az + 180) + ")")
        out.append("")
        out.append("Два момента: утро и вторая половина дня. Направление тени на фото покажет, какой из них.")
        out.append("Местное солнечное время ≈ UTC " + format(lon / 15, "+.1f") + " ч.")
    await say(u, "\n".join(out))


async def sun_text(lat, lon, date):
    try:
        p = {"lat": lat, "lng": lon, "date": date, "formatted": 0}
        j = await jget("https://api.sunrise-sunset.org/json", p)
        r = j["results"]
        assert j.get("status") == "OK"
    except Exception:
        return "Не удалось получить данные. Проверь координаты и дату."
    dl = int(r.get("day_length", 0))
    lines = ["🌅 " + format(lat, ".4f") + ", " + format(lon, ".4f") + " · " + date + " (UTC)", "",
             "Рассвет (гражд.): " + r["civil_twilight_begin"][11:16],
             "Восход: " + r["sunrise"][11:16],
             "Солнечный полдень: " + r["solar_noon"][11:16],
             "Закат: " + r["sunset"][11:16],
             "Сумерки до: " + r["civil_twilight_end"][11:16],
             "Длина дня: " + str(dl // 3600) + " ч " + str(dl % 3600 // 60) + " мин", "",
             "Подсказка: сдвиг солнечного полудня от 12:00 UTC даёт грубую оценку долготы "
             "(1 час = 15°, без поправки на уравнение времени)."]
    return "\n".join(lines)


async def sun_cmd(u, c):
    ll = latlon(c.args)
    if not ll:
        await say(u, "Пример: /sun 48.8584 2.2945 2024-05-01")
        return
    lat, lon, rest = ll
    date = rest[0] if rest else datetime.now(timezone.utc).strftime("%Y-%m-%d")
    try:
        parse_day(date)
    except Exception:
        await say(u, "Формат даты: 2024-05-01")
        return
    await say(u, await sun_text(lat, lon, date))


async def wx(u, c):
    ll = latlon(c.args)
    try:
        lat, lon, rest = ll
        date = rest[0]
        parse_day(date)
        hour = int(rest[1]) if len(rest) > 1 else None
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
    out = ["🌦 " + format(lat, ".4f") + ", " + format(lon, ".4f") + " · " + date + " (UTC)", "",
           "Температура: " + format(min(t), ".1f") + "…" + format(max(t), ".1f") + " °C"]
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


async def time_cmd(u, c):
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


async def ts_cmd(u, c):
    try:
        v = float(c.args[0]) if c.args else datetime.now(timezone.utc).timestamp()
        if v > 1e11:
            v /= 1000
        d = datetime.fromtimestamp(v, timezone.utc)
        await say(u, d.strftime("%Y-%m-%d %H:%M:%S") + " UTC\nUnix: " + str(int(v)))
    except Exception:
        await say(u, "Пример: /ts 1700000000")


# ================= АЛФАВИТЫ, СТРАНЫ, КОДЫ =================
SCRIPT_HINT = {
 "CYRILLIC": "кириллица (RU, UA, BY, BG, RS, MK, KZ, KG, MN и др.)",
 "LATIN": "латиница (очень много стран, смотри диакритику)",
 "GREEK": "греческий (GR, CY)", "ARABIC": "арабское письмо (арабский, персидский, урду и др.)",
 "HEBREW": "иврит (IL)", "HANGUL": "корейский (KR, KP)", "HIRAGANA": "японская азбука (JP)",
 "KATAKANA": "японская азбука (JP)", "CJK": "иероглифы (китайский, японский кандзи, корейская ханча)",
 "THAI": "тайский (TH)", "DEVANAGARI": "деванагари (хинди, маратхи, непальский; IN, NP)",
 "GEORGIAN": "грузинский (GE)", "ARMENIAN": "армянский (AM)", "BENGALI": "бенгальский (BD, IN)",
 "TAMIL": "тамильский (IN, LK)", "KHMER": "кхмерский (KH)", "LAO": "лаосский (LA)",
 "MYANMAR": "бирманский (MM)", "ETHIOPIC": "эфиопское письмо (ET, ER)", "SINHALA": "сингальский (LK)",
}

CHAR_HINT = [
 ("ыэъё", "русский (ы, э, ъ, ё)"), ("іїєґ", "украинский (і, ї, є, ґ)"), ("ў", "белорусский (ў)"),
 ("әөүұқғңһ", "казахский (ә, ө, ү, ұ, қ, ғ, ң, һ)"), ("ђћљњџ", "сербский (ђ, ћ, љ, њ, џ)"),
 ("ӊөү", "киргизский/монгольский (ө, ү)"),
 ("ąęłńśźż", "польский (ą, ę, ł, ń, ś, ź, ż)"), ("ěřůčšž", "чешский (ě, ř, ů, č, š, ž)"),
 ("ňťľĺŕ", "словацкий (ň, ť, ľ, ĺ, ŕ)"), ("őű", "венгерский (ő, ű)"),
 ("ãõ", "португальский (ã, õ)"), ("ñ¿¡", "испанский (ñ, ¿, ¡)"), ("ß", "немецкий (ß)"),
 ("åæø", "скандинавские (å, æ, ø)"), ("șțăâî", "румынский (ș, ț, ă, â, î)"),
 ("ğşıİ", "турецкий (ğ, ş, ı, İ)"), ("đ", "хорватский/сербский/вьетнамский (đ)"),
 ("ơư", "вьетнамский (ơ, ư)"), ("ėųįū", "литовский (ė, ų, į, ū)"), ("ēģķļņ", "латышский (ē, ģ, ķ, ļ, ņ)"),
 ("œçêèù", "французский (œ, ç, ê, è, ù)"), ("ðþ", "исландский (ð, þ)"), ("ŵŷ", "валлийский (ŵ, ŷ)"),
]


def script_report(t):
    cnt = {}
    for ch in t:
        if ch.isalpha():
            name = unicodedata.name(ch, "")
            key = name.split(" ")[0] if name else "?"
            cnt[key] = cnt.get(key, 0) + 1
    low = t.lower()
    hints = []
    for chars, lang in CHAR_HINT:
        found = [x for x in chars if x in low]
        if found:
            hints.append(lang)
    return cnt, hints


async def script_cmd(u, c):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /script Привіт, світе")
        return
    cnt, hints = script_report(t)
    if not cnt:
        await say(u, "Букв не найдено.")
        return
    total = sum(cnt.values())
    out = ["🔤 Алфавиты в тексте", ""]
    for k, v in sorted(cnt.items(), key=lambda x: -x[1]):
        out.append(k.title() + ": " + str(v) + " (" + format(100 * v / total, ".0f") + "%) — "
                   + SCRIPT_HINT.get(k, "другое письмо"))
    if hints:
        out.append("")
        out.append("Характерные буквы:")
        out += ["• " + h for h in hints]
    out.append("")
    out.append("Это подсказка, а не вывод: языки с общей письменностью легко спутать.")
    await say(u, "\n".join(out))


TLD = {
 "ru": "Россия", "su": "бывший СССР", "by": "Беларусь", "ua": "Украина", "kz": "Казахстан",
 "uz": "Узбекистан", "kg": "Кыргызстан", "tj": "Таджикистан", "tm": "Туркменистан",
 "az": "Азербайджан", "am": "Армения", "ge": "Грузия", "md": "Молдова", "lv": "Латвия",
 "lt": "Литва", "ee": "Эстония", "pl": "Польша", "de": "Германия", "fr": "Франция",
 "it": "Италия", "es": "Испания", "pt": "Португалия", "uk": "Великобритания",
 "ie": "Ирландия", "nl": "Нидерланды", "be": "Бельгия", "ch": "Швейцария", "at": "Австрия",
 "cz": "Чехия", "sk": "Словакия", "hu": "Венгрия", "ro": "Румыния", "bg": "Болгария",
 "gr": "Греция", "tr": "Турция", "il": "Израиль", "ir": "Иран", "iq": "Ирак",
 "sa": "Саудовская Аравия", "ae": "ОАЭ", "eg": "Египет", "za": "ЮАР", "ng": "Нигерия",
 "ke": "Кения", "in": "Индия", "pk": "Пакистан", "cn": "Китай", "jp": "Япония",
 "kr": "Южная Корея", "kp": "КНДР", "tw": "Тайвань", "hk": "Гонконг", "sg": "Сингапур",
 "th": "Таиланд", "vn": "Вьетнам", "id": "Индонезия", "my": "Малайзия", "ph": "Филиппины",
 "au": "Австралия", "nz": "Новая Зеландия", "ca": "Канада", "us": "США", "mx": "Мексика",
 "br": "Бразилия", "ar": "Аргентина", "cl": "Чили", "co": "Колумбия", "pe": "Перу",
 "ve": "Венесуэла", "se": "Швеция", "no": "Норвегия", "fi": "Финляндия", "dk": "Дания",
 "is": "Исландия", "rs": "Сербия", "hr": "Хорватия", "si": "Словения",
 "ba": "Босния и Герцеговина", "mk": "Северная Македония", "al": "Албания", "cy": "Кипр",
 "mt": "Мальта", "lu": "Люксембург", "eu": "Европейский союз", "me": "Черногория",
 "io": "Британская территория в Индийском океане (часто для IT)", "tv": "Тувалу (часто для видео)",
 "ai": "Ангилья (часто для ИИ)", "fm": "Микронезия (часто для радио)", "ly": "Ливия",
}

CALLCODES = {
 "1": "США/Канада", "7": "Россия/Казахстан", "20": "Египет", "27": "ЮАР", "30": "Греция",
 "31": "Нидерланды", "32": "Бельгия", "33": "Франция", "34": "Испания", "36": "Венгрия",
 "39": "Италия", "40": "Румыния", "41": "Швейцария", "43": "Австрия", "44": "Великобритания",
 "45": "Дания", "46": "Швеция", "47": "Норвегия", "48": "Польша", "49": "Германия",
 "51": "Перу", "52": "Мексика", "54": "Аргентина", "55": "Бразилия", "56": "Чили",
 "57": "Колумбия", "58": "Венесуэла", "60": "Малайзия", "61": "Австралия", "62": "Индонезия",
 "63": "Филиппины", "64": "Новая Зеландия", "65": "Сингапур", "66": "Таиланд", "81": "Япония",
 "82": "Южная Корея", "84": "Вьетнам", "86": "Китай", "90": "Турция", "91": "Индия",
 "92": "Пакистан", "93": "Афганистан", "94": "Шри-Ланка", "98": "Иран", "212": "Марокко",
 "213": "Алжир", "216": "Тунис", "234": "Нигерия", "254": "Кения", "351": "Португалия",
 "353": "Ирландия", "354": "Исландия", "358": "Финляндия", "370": "Литва", "371": "Латвия",
 "372": "Эстония", "373": "Молдова", "374": "Армения", "375": "Беларусь", "380": "Украина",
 "381": "Сербия", "385": "Хорватия", "420": "Чехия", "421": "Словакия", "966": "Саудовская Аравия",
 "971": "ОАЭ", "972": "Израиль", "992": "Таджикистан", "993": "Туркменистан", "994": "Азербайджан",
 "995": "Грузия", "996": "Кыргызстан", "998": "Узбекистан",
}


def code_lookup(t):
    t = t.strip().lower()
    if not t:
        return None
    if t.startswith("+") or t.isdigit():
        digits = re.sub(r"\D", "", t)
        for n in (3, 2, 1):
            if digits[:n] in CALLCODES:
                return "📞 Код +" + digits[:n] + ": " + CALLCODES[digits[:n]] \
                    + "\nТолько страна по коду, без данных об абоненте."
        return "Код не найден в таблице."
    tld = t.lstrip(".")
    if tld in TLD:
        return "🌐 ." + tld + ": " + TLD[tld]
    res = []
    for k, v in TLD.items():
        if tld in v.lower():
            res.append("домен ." + k + " — " + v)
    for k, v in CALLCODES.items():
        if tld in v.lower():
            res.append("телефонный код +" + k + " — " + v)
    return "\n".join(res[:10]) if res else None


async def code_cmd(u, c):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /code .br\n/code +49\n/code Бразилия")
        return
    r = code_lookup(t)
    await say(u, r or "Ничего не найдено.")


def snowflake_report(n):
    out = []
    for name, epoch in (("X (Twitter)", 1288834974657), ("Discord", 1420070400000)):
        ms = (n >> 22) + epoch
        try:
            d = datetime.fromtimestamp(ms / 1000, timezone.utc)
        except Exception:
            continue
        if 2006 <= d.year <= datetime.now(timezone.utc).year + 1:
            out.append(name + ": " + d.strftime("%Y-%m-%d %H:%M:%S") + " UTC")
    return out


async def snowflake_cmd(u, c):
    if not c.args or not c.args[0].isdigit():
        await say(u, "Пример: /snowflake 1460000000000000000")
        return
    r = snowflake_report(int(c.args[0]))
    if not r:
        await say(u, "Дата получается неправдоподобной: возможно, это не snowflake-ID.")
        return
    await say(u, "🕰 Время создания по ID:\n" + "\n".join(r)
              + "\n\nПодходит тот сервис, чей ID ты проверяешь. Остальное игнорируй.")


def hash_guess(h):
    h = h.strip()
    if h.startswith(("$2a$", "$2b$", "$2y$")) and len(h) == 60:
        return ["bcrypt"]
    if h.startswith("$1$"):
        return ["md5crypt"]
    if h.startswith("$5$"):
        return ["sha256crypt"]
    if h.startswith("$6$"):
        return ["sha512crypt"]
    if h.startswith("$argon2"):
        return ["Argon2"]
    if re.fullmatch(r"[a-fA-F0-9]+", h):
        table = {32: ["MD5", "NTLM", "MD4"], 40: ["SHA-1"], 56: ["SHA-224"],
                 64: ["SHA-256", "SHA3-256"], 96: ["SHA-384"], 128: ["SHA-512", "SHA3-512", "Whirlpool"]}
        return table.get(len(h), [])
    return []


async def hashid(u, c):
    h = "".join(c.args)
    if not h:
        await say(u, "Пример: /hashid 5d41402abc4b2a76b9719d911017c592")
        return
    g = hash_guess(h)
    await say(u, ("Возможные типы: " + ", ".join(g)) if g else "Тип не определён.")


async def caesar(u, c):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /caesar Khoor Zruog")
        return
    out = []
    for k in range(1, 26):
        s = ""
        for ch in t:
            if "A" <= ch <= "Z":
                s += chr((ord(ch) - 65 + k) % 26 + 65)
            elif "a" <= ch <= "z":
                s += chr((ord(ch) - 97 + k) % 26 + 97)
            else:
                s += ch
        out.append(str(k).rjust(2) + ": " + s)
    await say(u, "\n".join(out))


# ================= ДОМЕНЫ, IP, ССЫЛКИ =================
DOM = re.compile(r"^[a-z0-9.-]+\.[a-z]{2,}$")
URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.I)
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
HASH_RE = re.compile(r"\b(?:[a-fA-F0-9]{64}|[a-fA-F0-9]{40}|[a-fA-F0-9]{32})\b")
DOM_RE = re.compile(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", re.I)


def get_domain(c):
    if not c.args:
        return None
    d = c.args[0].lower().replace("https://", "").replace("http://", "").split("/")[0]
    return d if DOM.match(d) else None


def norm_url(c):
    if not c.args:
        return None
    a = c.args[0]
    if a.startswith(("http://", "https://")):
        return a
    head = a.lower().split("/")[0]
    return "https://" + a if DOM.match(head) else None


async def dork(u, c):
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


async def domain(u, c):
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
    out.append("\nЕщё: /subs " + d + " · /robots " + d + " · /headers " + d)
    await say(u, "\n".join(out))


async def subs(u, c):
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


async def ip_cmd(u, c):
    try:
        ip = ipaddress.ip_address(c.args[0])
    except Exception:
        await say(u, "Пример: /ip 8.8.8.8")
        return
    if not ip.is_global:
        await say(u, "Это не публичный IP-адрес.")
        return
    await u.effective_chat.send_action("typing")
    s = str(ip)
    out = ["🛰 " + s + "\n"]
    try:
        j = await jget("https://rdap.org/ip/" + s, timeout=12)
        out.append("Сеть: " + str(j.get("name", "?")) + " (" + str(j.get("startAddress", "?"))
                   + " – " + str(j.get("endAddress", "?")) + ")")
        if j.get("country"):
            out.append("Страна по реестру: " + j["country"])
        out.append("Реестр показывает, кому выдана сеть, а не где физически находится пользователь.")
    except Exception:
        out.append("RDAP сейчас недоступен.")
    out.append("")
    out.append("ipinfo: https://ipinfo.io/" + s)
    out.append("Shodan: https://www.shodan.io/host/" + s)
    out.append("Censys: https://search.censys.io/hosts/" + s)
    out.append("AbuseIPDB: https://www.abuseipdb.com/check/" + s)
    out.append("VirusTotal: https://www.virustotal.com/gui/ip-address/" + s)
    out.append("BGP: https://bgp.he.net/ip/" + s)
    await say(u, "\n".join(out))


async def unshorten(u, c):
    url = norm_url(c)
    if not url:
        await say(u, "Пример: /unshorten https://bit.ly/xxxx")
        return
    await u.effective_chat.send_action("typing")
    try:
        hops, hdr, _ = await guarded_get(url)
    except ValueError as e:
        await say(u, "Не удалось: " + str(e))
        return
    except Exception:
        await say(u, "Сайт не отвечает или недоступен.")
        return
    out = ["🔗 Цепочка переходов", ""]
    for i, (st, link) in enumerate(hops, 1):
        out.append(str(i) + ". [" + str(st) + "] " + link)
    out.append("")
    out.append("Конечный адрес: " + hops[-1][1])
    out.append("Безопасный вид: " + hops[-1][1].replace("http", "hxxp").replace(".", "[.]"))
    await say(u, "\n".join(out))


SEC_HEADERS = ["strict-transport-security", "content-security-policy", "x-frame-options",
               "x-content-type-options", "referrer-policy", "permissions-policy"]
SHOW_HEADERS = ["server", "content-type", "content-length", "last-modified", "date",
                "x-powered-by", "via", "cf-ray", "x-cache", "set-cookie"]


async def headers_cmd(u, c):
    url = norm_url(c)
    if not url:
        await say(u, "Пример: /headers example.com")
        return
    await u.effective_chat.send_action("typing")
    try:
        hops, hdr, _ = await guarded_get(url)
    except ValueError as e:
        await say(u, "Не удалось: " + str(e))
        return
    except Exception:
        await say(u, "Сайт не отвечает или недоступен.")
        return
    out = ["🧾 " + hops[-1][1], "Код ответа: " + str(hops[-1][0]), ""]
    for k in SHOW_HEADERS:
        if k in hdr:
            v = hdr[k]
            if k == "set-cookie":
                v = "есть (значения скрыты)"
            out.append(k + ": " + v[:150])
    out.append("")
    out.append("Заголовки безопасности:")
    for k in SEC_HEADERS:
        out.append(("✅ " if k in hdr else "❌ ") + k)
    if len(hops) > 1:
        out.append("")
        out.append("Редиректов: " + str(len(hops) - 1))
    await say(u, "\n".join(out))


async def robots(u, c):
    url = norm_url(c)
    if not url:
        await say(u, "Пример: /robots example.com")
        return
    p = urlparse(url)
    target = p.scheme + "://" + p.netloc + "/robots.txt"
    await u.effective_chat.send_action("typing")
    try:
        hops, hdr, body = await guarded_get(target, want_body=True, max_bytes=5000)
    except ValueError as e:
        await say(u, "Не удалось: " + str(e))
        return
    except Exception:
        await say(u, "Сайт не отвечает или недоступен.")
        return
    status = hops[-1][0]
    if status != 200 or not body:
        await say(u, "robots.txt не найден (код " + str(status) + ").")
        return
    text = body.decode("utf-8", "replace")
    maps = [ln.split(":", 1)[1].strip() for ln in text.splitlines() if ln.lower().startswith("sitemap:")]
    out = ["🤖 " + target, "", text[:3200]]
    if maps:
        out.append("")
        out.append("Карты сайта:")
        out += maps[:5]
    await say(u, "\n".join(out))


async def rev(u, c):
    url = c.args[0] if c.args and c.args[0].startswith(("http://", "https://")) else None
    if not url:
        await say(u, "Пример: /rev https://site.com/photo.jpg\n(нужна прямая ссылка на картинку)")
        return
    e = quote_plus(url)
    await say(u, "\n".join([
        "🔁 Обратный поиск", "",
        "Google Lens: https://lens.google.com/uploadbyurl?url=" + e,
        "TinEye: https://tineye.com/search?url=" + e,
        "Yandex: https://yandex.com/images/search?rpt=imageview&url=" + e,
        "Bing: https://www.bing.com/images/search?view=detailv2&iss=sbi&q=imgurl:" + e]))


async def archive(u, c):
    url = c.args[0] if c.args and c.args[0].startswith(("http://", "https://")) else None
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


async def wiki(u, c):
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


_VOCAB = []


def vocab():
    if not _VOCAB:
        words = set()
        for cat, n, url, d, tg in RES:
            words.update(tokens(n + " " + tg))
        for k in GLOSS:
            words.update(tokens(k))
        for cmd, d, tg in TOOLS_IDX:
            words.update(tokens(cmd + " " + tg))
        _VOCAB.extend(sorted(words))
    return _VOCAB


def suggest(toks):
    out = []
    for t in toks:
        m = difflib.get_close_matches(t, vocab(), n=1, cutoff=0.78)
        if m and m[0] != t:
            out.append(m[0])
    return out


def search_all(toks):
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
    pg = []
    for k in PAGE_KEYS:
        txt = TOPICS[k]
        title = txt.split("\n")[0]
        s = score(title.lower(), "", txt.lower(), toks)
        if s:
            pg.append((s, title, k))
    pg.sort(key=lambda x: -x[0])
    return rs, gl, tl, pg


async def find(u, c):
    q = " ".join(c.args).strip()
    toks = tokens(q)
    if not toks:
        await say(u, "Пример: /find самолёты\nили /find спутниковые снимки")
        return
    rs, gl, tl, pg = search_all(toks)
    out = ["🔍 «" + q + "»\n"]
    if rs:
        out.append("📚 Ресурсы:")
        for _, n, url, d in rs[:6]:
            out.append("• " + n + " — " + d + "\n" + url)
        out.append("")
    if pg:
        out.append("📄 Страницы и чек-листы:")
        for _, title, k in pg[:3]:
            out.append("• " + title + " → /page " + k)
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
    if not (rs or gl or tl or pg):
        out.append("В каталоге ничего не нашлось.")
        sg = suggest(toks)
        if sg:
            out.append("Возможно, ты имел в виду: " + ", ".join(sg) + "\nПопробуй: /find " + " ".join(sg))
        out.append("")
    e = quote_plus(q)
    out.append("🌐 Искать в сети:")
    out.append("Google: https://www.google.com/search?q=" + e)
    out.append("DuckDuckGo: https://duckduckgo.com/?q=" + e)
    out.append("Yandex: https://yandex.com/search/?text=" + e)
    out.append("Bing: https://www.bing.com/search?q=" + e)
    out.append("")
    out.append("Википедия: /wiki " + q)
    await say(u, "\n".join(out))


async def gloss(u, c):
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
async def hash_cmd(u, c):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /hash привет")
        return
    b = t.encode()
    await say(u, "MD5: " + hashlib.md5(b).hexdigest() + "\nSHA1: " + hashlib.sha1(b).hexdigest()
              + "\nSHA256: " + hashlib.sha256(b).hexdigest())


async def b64(u, c):
    t = " ".join(c.args)
    await say(u, base64.b64encode(t.encode()).decode() if t else "Пример: /b64 привет")


async def unb64(u, c):
    try:
        await say(u, base64.b64decode(" ".join(c.args), validate=True).decode("utf-8", "replace"))
    except Exception:
        await say(u, "Не похоже на корректный base64.")


async def rot13(u, c):
    t = " ".join(c.args)
    await say(u, codecs.encode(t, "rot_13") if t else "Пример: /rot13 hello")


async def hex_cmd(u, c):
    t = " ".join(c.args)
    await say(u, t.encode().hex() if t else "Пример: /hex привет")


async def unhex(u, c):
    try:
        await say(u, bytes.fromhex("".join(c.args)).decode("utf-8", "replace"))
    except Exception:
        await say(u, "Не похоже на корректный hex.")


async def urlenc(u, c):
    t = " ".join(c.args)
    await say(u, quote(t, safe="") if t else "Пример: /urlenc привет мир")


async def urldec(u, c):
    t = " ".join(c.args)
    await say(u, unquote(t) if t else "Пример: /urldec %D0%BF%D1%80%D0%B8%D0%B2%D0%B5%D1%82")


async def defang(u, c):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /defang https://example.com/page")
        return
    await say(u, t.replace("http", "hxxp").replace("HTTP", "HXXP").replace(".", "[.]"))


async def refang(u, c):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /refang hxxps://example[.]com")
        return
    pairs = (("[.]", "."), ("(.)", "."), ("[:]", ":"), ("hxxp", "http"), ("hXXp", "http"), ("HXXP", "HTTP"))
    for a, b_ in pairs:
        t = t.replace(a, b_)
    await say(u, t)


async def extract(u, c):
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


def notes_text(uid, cap=4000, flt=None):
    lst = load_notes().get(str(uid), [])
    parts = []
    for i, n in enumerate(lst, 1):
        if flt and flt.lower() not in n["x"].lower():
            continue
        parts.append(str(i) + ". [" + n["t"] + " UTC]\n" + n["x"])
    if not parts:
        return "Заметок пока нет." if not flt else "По запросу ничего не найдено."
    t = "\n\n".join(parts)
    return t[:cap] if cap else t


async def note(u, c):
    t = " ".join(c.args)
    if not t:
        await say(u, "Пример: /note нашёл первоисточник видео #видео")
        return
    d = load_notes()
    lst = d.setdefault(str(u.effective_user.id), [])
    lst.append({"t": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "x": t[:1000]})
    save_notes(d)
    await say(u, "Заметка №" + str(len(lst)) + " сохранена.")


async def notes_cmd(u, c):
    await say(u, notes_text(u.effective_user.id))


async def nfind(u, c):
    t = " ".join(c.args).strip()
    if not t:
        await say(u, "Пример: /nfind #видео")
        return
    await say(u, notes_text(u.effective_user.id, flt=t))


async def delnote(u, c):
    d = load_notes()
    lst = d.get(str(u.effective_user.id), [])
    try:
        lst.pop(int(c.args[0]) - 1)
        save_notes(d)
        await say(u, "Удалено.")
    except Exception:
        await say(u, "Пример: /delnote 2")


async def clearnotes(u, c):
    d = load_notes()
    d.pop(str(u.effective_user.id), None)
    save_notes(d)
    await say(u, "Все заметки удалены.")


async def export_cmd(u, c):
    bio = io.BytesIO(notes_text(u.effective_user.id, None).encode("utf-8"))
    bio.name = "notes.txt"
    await u.message.reply_document(bio)


async def backup_cmd(u, c):
    lst = load_notes().get(str(u.effective_user.id), [])
    if not lst:
        await say(u, "Заметок пока нет.")
        return
    bio = io.BytesIO(json.dumps(lst, ensure_ascii=False, indent=1).encode("utf-8"))
    bio.name = "notes_backup.json"
    await u.message.reply_document(bio, caption="Резервная копия. Чтобы восстановить, отправь этот файл боту.")


async def import_doc(u, c):
    doc = u.message.document
    if doc.file_size and doc.file_size > 1000000:
        await say(u, "Файл слишком большой.")
        return
    f = await doc.get_file()
    data = await f.download_as_bytearray()
    try:
        items = json.loads(bytes(data).decode("utf-8"))
        ok = [{"t": str(i["t"])[:20], "x": str(i["x"])[:1000]} for i in items if "t" in i and "x" in i]
    except Exception:
        await say(u, "Не похоже на резервную копию заметок.")
        return
    d = load_notes()
    lst = d.setdefault(str(u.effective_user.id), [])
    lst.extend(ok[:500])
    save_notes(d)
    await say(u, "Восстановлено заметок: " + str(len(ok[:500])) + ". Всего: " + str(len(lst)))


# ================= EXIF =================
def dms_to_dec(t, ref):
    v = float(t[0]) + float(t[1]) / 60 + float(t[2]) / 3600
    return -v if ref in ("S", "W") else v


async def exif_doc(u, c):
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
        lines.append("Камера: " + (make + " " + model).strip())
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
            lines.append("Тени и солнце: /sunpath " + format(lat, ".4f") + " " + format(lon, ".4f") + " " + day)
    else:
        lines.append("GPS: нет")
    if len(lines) == 2 and lines[1] == "GPS: нет":
        lines.insert(1, "Метаданных почти нет (возможно, очищены).")
    await say(u, "\n".join(lines))


async def photo_msg(u, c):
    await say(u, "Telegram удаляет метаданные из обычных фото. Отправь снимок как файл "
                 "(скрепка → Файл), и я проверю EXIF.")


# ================= ВИКТОРИНА =================
QUIZ = [
 ("В Великобритании движение…", ["правостороннее", "левостороннее", "зависит от региона", "одностороннее"], 1,
  "В Великобритании левостороннее движение, руль чаще справа."),
 ("В полдень в северном полушарии (севернее тропиков) тень от вертикального столба направлена…",
  ["на юг", "на восток", "на север", "на запад"], 2, "Солнце в полдень на юге, значит тень падает на север."),
 ("Какой домен верхнего уровня у Бразилии?", [".bz", ".br", ".bo", ".bs"], 1,
  ".br — Бразилия. .bz — Белиз, .bo — Боливия, .bs — Багамы."),
 ("Сколько километров примерно в одном градусе долготы на экваторе?", ["11", "40", "111", "1111"], 2,
  "Около 111 км. К полюсам расстояние сокращается."),
 ("Что такое EXIF?", ["формат видео", "метаданные снимка: камера, дата, иногда GPS", "сервис карт", "тип шифрования"], 1,
  "EXIF — метаданные, которые камера записывает в файл."),
 ("Что покажет Wayback Machine?", ["погоду", "сохранённые копии страниц", "положение судов", "позиции самолётов"], 1,
  "Это архив веб-страниц."),
 ("Оценка B2 по шкале Admiralty означает…",
  ["источник ненадёжен, информация подтверждена", "источник обычно надёжен, информация вероятно верна",
   "оценить нельзя", "источник полностью надёжен, информация подтверждена"], 1,
  "B — обычно надёжен, 2 — вероятно верна."),
 ("В какой из стран левостороннее движение?", ["Франция", "Германия", "Япония", "Бразилия"], 2,
  "В Японии левостороннее движение."),
 ("Откуда бесплатно брать снимки Sentinel?", ["Copernicus Browser", "Wayback Machine", "SunCalc", "crt.sh"], 0,
  "Copernicus Browser даёт доступ к снимкам Sentinel."),
 ("Солнечный полдень на 30° в.д. наступает примерно в … UTC (без поправки на уравнение времени)",
  ["08:00", "10:00", "12:00", "14:00"], 1, "Каждые 15° долготы — 1 час. 30° в.д. — на 2 часа раньше 12:00 UTC."),
 ("Что делает defang со ссылкой?", ["ускоряет её", "обезвреживает, чтобы её нельзя было открыть случайно",
                                      "сокращает", "шифрует"], 1, "Ссылку меняют на вид hxxp и [.]."),
 ("Какая DNS-запись указывает почтовые серверы домена?", ["A", "MX", "TXT", "NS"], 1,
  "MX — почтовые серверы."),
 ("Для чего удобны журналы Certificate Transparency (crt.sh)?",
  ["для поиска поддоменов", "для прогноза погоды", "для обратного поиска фото", "для расчёта теней"], 0,
  "В сертификатах часто видны имена поддоменов."),
 ("Азимут 90° — это направление на…", ["север", "восток", "юг", "запад"], 1,
  "0° — север, 90° — восток, 180° — юг, 270° — запад."),
 ("Что произойдёт с EXIF, если отправить снимок в Telegram как «Фото», а не как файл?",
  ["сохранится", "метаданные будут удалены", "добавится GPS", "фото зашифруется"], 1,
  "Telegram удаляет метаданные из сжатых фото."),
 ("Как лучше подтверждать вывод?", ["одним источником", "минимум двумя независимыми источниками",
                                      "слухами", "по числу репостов"], 1, "Независимое подтверждение снижает риск ошибки."),
 ("Что делает оператор site:example.com в поиске?", ["показывает результаты только с этого домена",
                                                      "показывает погоду", "считает расстояние", "показывает цены"], 0,
  "Оператор site: ограничивает поиск доменом."),
 ("Длина тени равна высоте предмета. Какова высота Солнца над горизонтом?", ["15°", "30°", "45°", "60°"], 2,
  "tg(h) = 1, значит h = 45°."),
]


def quiz_q(st):
    qid = st["ids"][st["i"]]
    question, opts, _, _ = QUIZ[qid]
    rows = [[B(o, callback_data="z:a:" + str(k))] for k, o in enumerate(opts)]
    rows.append([B("🏠 Меню", callback_data="m:main")])
    return "🎯 Вопрос " + str(st["i"] + 1) + "/" + str(len(st["ids"])) + "\n\n" + question, M(rows)


async def quiz_step(q, c, key):
    c.user_data.pop("wait", None)
    st = c.user_data.get("quiz")
    if key == "start":
        st = {"ids": random.sample(range(len(QUIZ)), 6), "i": 0, "s": 0}
        c.user_data["quiz"] = st
        text, kb = quiz_q(st)
        await show(q, text, kb)
        return
    if not st:
        await show(q, "Викторина не начата.", M([[B("🎯 Начать", callback_data="z:start")]]))
        return
    if key.startswith("a:"):
        if st["i"] >= len(st["ids"]):
            return
        k = int(key[2:])
        question, opts, ok, expl = QUIZ[st["ids"][st["i"]]]
        right = (k == ok)
        if right:
            st["s"] += 1
        head = "✅ Верно!" if right else "❌ Неверно. Правильный ответ: " + opts[ok]
        st["i"] += 1
        last = st["i"] >= len(st["ids"])
        btn = B("🏁 Итог", callback_data="z:end") if last else B("➡️ Далее", callback_data="z:next")
        await show(q, question + "\n\n" + head + "\n" + expl, M([[btn]]))
    elif key == "next":
        if st["i"] < len(st["ids"]):
            text, kb = quiz_q(st)
            await show(q, text, kb)
    elif key == "end":
        n = len(st["ids"])
        kb = M([[B("🔁 Ещё раз", callback_data="z:start"), B("🏠 Меню", callback_data="m:main")]])
        await show(q, "🏁 Итог: " + str(st["s"]) + " из " + str(n), kb)


async def quiz_cmd(u, c):
    st = {"ids": random.sample(range(len(QUIZ)), 6), "i": 0, "s": 0}
    c.user_data["quiz"] = st
    c.user_data.pop("wait", None)
    text, kb = quiz_q(st)
    await u.message.reply_text(text, reply_markup=kb)


# ================= ОБРАБОТКА ТЕКСТА =================
COMMANDS = {
 "find": find, "gloss": gloss, "wiki": wiki, "code": code_cmd, "coords": coords_cmd,
 "geocode": geocode, "fmt": fmt_cmd, "maps": maps_cmd, "dist": dist, "mid": mid_cmd,
 "dest": dest, "conv": conv, "sunpos": pos_cmd, "sunpath": sunpath, "shadowtime": shadowtime,
 "shadow": shadow, "sun": sun_cmd, "wx": wx, "time": time_cmd, "ts": ts_cmd, "script": script_cmd,
 "dork": dork, "domain": domain, "subs": subs, "ip": ip_cmd, "unshorten": unshorten,
 "headers": headers_cmd, "robots": robots, "rev": rev, "archive": archive,
 "hash": hash_cmd, "hashid": hashid, "snowflake": snowflake_cmd, "b64": b64, "unb64": unb64,
 "rot13": rot13, "caesar": caesar, "hex": hex_cmd, "unhex": unhex, "urlenc": urlenc,
 "urldec": urldec, "defang": defang, "refang": refang, "extract": extract,
 "note": note, "nfind": nfind, "delnote": delnote, "notes": notes_cmd,
 "clearnotes": clearnotes, "export": export_cmd, "backup": backup_cmd,
}


async def offer(u, c, t):
    t = t.strip()
    m = URL_RE.search(t)
    if m:
        c.user_data["arg"] = m.group(0)
        kb = M([[B("🔗 Раскрыть", callback_data="u:unshorten"), B("🗄 Архив", callback_data="u:archive")],
                [B("🧾 Заголовки", callback_data="u:headers"), B("🔁 Поиск по фото", callback_data="u:rev")],
                [B("🌐 Домен сайта", callback_data="u:domain"), B("🤖 robots.txt", callback_data="u:robots")]])
        await u.message.reply_text("Нашёл ссылку. Что сделать?", reply_markup=kb)
        return True
    if " " not in t:
        try:
            ip = ipaddress.ip_address(t)
            if ip.is_global:
                c.user_data["arg"] = t
                kb = M([[B("🛰 Данные по IP", callback_data="u:ip")]])
                await u.message.reply_text("Это IP-адрес. Что сделать?", reply_markup=kb)
                return True
        except ValueError:
            pass
        if DOM.match(t.lower()):
            c.user_data["arg"] = t.lower()
            kb = M([[B("🌐 Домен", callback_data="u:domain"), B("🧬 Поддомены", callback_data="u:subs")],
                    [B("🔍 Dorks", callback_data="u:dork"), B("🤖 robots.txt", callback_data="u:robots")],
                    [B("🧾 Заголовки", callback_data="u:headers")]])
            await u.message.reply_text("Это похоже на домен. Что сделать?", reply_markup=kb)
            return True
    return False


async def text_msg(u, c):
    t = u.message.text
    w = c.user_data.get("wait")
    if w in COMMANDS:
        c.args = t.split()
        await COMMANDS[w](u, c)
        return
    r = parse_coords(t)
    if r and -90 <= r[0] <= 90 and -180 <= r[1] <= 180:
        await send_coords(u, r[0], r[1])
        return
    if await offer(u, c, t):
        return
    if u.effective_chat.type == "private":
        await say(u, "Не понял. /menu — меню, /find слово — поиск по ресурсам и боту.")


async def gate(u, c):
    if not ALLOWED:
        return
    usr = u.effective_user
    if usr is None or usr.id in ALLOWED:
        return
    if u.callback_query:
        await u.callback_query.answer("Доступ закрыт", show_alert=True)
    elif u.effective_message:
        await u.effective_message.reply_text("Доступ закрыт.")
    raise ApplicationHandlerStop


async def on_error(u, c):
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
      BotCommand("fmt", "UTM, Geohash, Plus Code"), BotCommand("sunpos", "Положение Солнца"),
      BotCommand("sunpath", "Путь Солнца за день"), BotCommand("shadowtime", "Время по тени"),
      BotCommand("wx", "Погода в прошлом"), BotCommand("domain", "Анализ домена"),
      BotCommand("subs", "Поддомены"), BotCommand("ip", "Данные по IP"),
      BotCommand("unshorten", "Раскрыть ссылку"), BotCommand("headers", "HTTP-заголовки"),
      BotCommand("robots", "robots.txt"), BotCommand("rev", "Обратный поиск фото"),
      BotCommand("archive", "Веб-архив"), BotCommand("script", "Алфавит надписи"),
      BotCommand("code", "Страна по домену или коду"), BotCommand("extract", "Достать IOC"),
      BotCommand("note", "Добавить заметку"), BotCommand("notes", "Мои заметки"),
      BotCommand("quiz", "Викторина"), BotCommand("about", "О боте"),
    ])


def main():
    threading.Thread(target=run_server, daemon=True).start()
    asyncio.set_event_loop(asyncio.new_event_loop())
    app = Application.builder().token(os.environ["BOT_TOKEN"]).post_init(post_init).build()
    app.add_handler(TypeHandler(Update, gate), group=-1)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("about", about_cmd))
    app.add_handler(CommandHandler("page", page_cmd))
    app.add_handler(CommandHandler("quiz", quiz_cmd))
    for name, fn in COMMANDS.items():
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.Document.IMAGE, exif_doc))
    app.add_handler(MessageHandler(filters.Document.FileExtension("json"), import_doc))
    app.add_handler(MessageHandler(filters.PHOTO, photo_msg))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_msg))
    app.add_error_handler(on_error)
    app.run_polling()


if __name__ == "__main__":
    main()
