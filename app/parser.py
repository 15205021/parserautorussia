import asyncio
import logging
import time
from aiofiles import open
from os.path import exists
from bs4 import BeautifulSoup as bs
from aiogram.utils import markdown as fmt
links = (
    ('https://auto.ru/cars/all/?sort=cr_date-desc', 1),  # DONE !
    ('https://auto.drom.ru', 0),  # DONE +
    ('https://turbopoisk.com', 4),  # DONE +
    ('https://t.me/s/AVTORINOK_TUT', 3),  # DONE +
    ('https://russia.irr.ru/cars/passenger/sort/date_sort:desc/', 2)  # DONE +
)
type_selectors = ('drom', 'auto', 'irr', 't', 'turbopoisk')
selectors = (
    ('.css-5l099z.ewrty961', ''),  # drom
    ('.ListingItem', ''),     # auto
    (  # irr
        '.listing__item',
    ),
    (  # t
     '.tgme_widget_message_text',
     '.tgme_widget_message_grouped_layer a:nth-child(1)',
     '.time'
    ),
    (  # turbopoisk
        '.cart',  # block
        '.place',
        '.dont_back h3',
        '.city',
        '.character_link h3',
        '.character_link p:nth-child(3)',
        '.character_link p:nth-child(4)',
        '.character_link p:nth-child(2)',
        '.cart img'
    ),
)
# сайт, модель, год, регион, стоимость, пробег, двигатель: {топливо} {объём}, тип коробки и др


async def get_type(target: list or str, param: list or tuple):
    param = tuple(map(lambda x: x.lower(), param))
    for t in target:
        if ' '.join(param).find(t.lower()) != -1:
            return 1
    else:
        return 0


async def check_target(target: list, param: list or tuple):
    for t in target:
        if ' '.join(list(map(lambda x: x.lower(), param))).find(t.lower()) == -1:
            return 0
    else:
        return 1


async def scan(page, t_selector, target, end_r, param):
    all_results = False if ' '.join(target) != 'искать всё!' else True
    price_f, mileage_f = [], []
    for i in param:
        if i.split(':')[0] == 'price':
            price_f = tuple(map(int, i.split(':')[1].split()))
        if i.split(':')[0] == 'mileage':
            mileage_f = tuple(map(int, i.split(':')[1].split()))
    n_selector = t_selector
    selector = selectors[n_selector]
    type_selector = type_selectors[n_selector]
    end_request = end_r
    soup = bs(page, 'lxml')
    models = []
    models_s = ''
    count = len(soup.select(selector[0]))
    if type_selector == 'turbopoisk':
        flag = True
        type_site = {
            'YOULA': 'https://youla.ru/all/auto',
            'AVITO.RU': 'https://www.avito.ru/rossiya/avtomobili?cd=1&s=104',
            'DROM.RU': 'https://auto.drom.ru',
            'AUTO.RU': 'https://auto.ru/cars/all/?sort=cr_date-desc'
        }
        type_body = ('внедорожник', 'кабриолет', 'компакт-кар', 'кроссовер', 'купе', 'лимузин', 'минивэн', 'пикап',
                     'седан', 'универсал', 'хетчбэк', 'микроавтобус')
        type_kpp = ['робот', 'механика', 'автомат', 'вариатор']
        type_fuel = ['бензин', 'дизель', 'гибрид', 'электро', 'турбированный', 'атмосферный',
                     'газоболлоное оборудование']
        for param in range(count):
            id_car = soup.select(selector[0])[param].select('.col-xs-12 div')[0].get('id')
            if end_request != 0:
                if end_request == id_car:
                    break
            title = soup.select(selector[1])[param].text.split(': ')[1].split()
            # сайт
            site = type_site[title[0]] if type_site.get(title[0]) is not None else title[0]
            # модель и год
            model_car, year = soup.select(selector[2])[param].text.split(', ')
            year = f'Год: {year}'
            # регион
            region = f"Регион: {soup.select(selector[3])[param].text.split(',')[0]}"
            # стоимость
            price_s = soup.select(selector[4])[param].text.split('р.')[0]
            if price_f[0] <= int(''.join(price_s.split())) <= price_f[1]:
                price = f"<b>Цена: {price_s}руб</b>"
            else:
                continue
            # двигатель, пробег, тип коробки
            volume, mileage, kpp = ['']*3
            param1 = soup.select(selector[5])[param].text.split(', ')
            k = 3
            engine = []
            if param1[0] != 0:
                try:
                    if 'л' in ' '.join(param1):
                        volume = param1[k - 3]
                        engine.append(volume)
                    else:
                        k -= 1
                    if 'км' in ' '.join(param1):
                        if mileage_f[0]//1000 <= int(''.join(param1[k - 2].split('т.')[0].strip().split())) <= mileage_f[1]//1000:
                            mileage = f'Пробег: {param1[k - 2]}'
                        else:
                            continue
                    else:
                        k -= 1
                    if await get_type(type_kpp, param1):
                        kpp = f'КПП: {param1[k - 1]}'
                except Exception as e:
                    logging.error(f'param1: {e} {param1}')
            # кузов, топливо, привод
            body, fuel, privod = ['']*3
            param2 = soup.select(selector[6])[param].text.split(', ')
            k = 3
            if param2[0] != '':
                try:
                    if await get_type(type_body, param2):
                        body = f'Кузов {param2[k - 3]}'
                    else:
                        k -= 1
                    if await get_type(type_fuel, param2):
                        fuel = param2[k - 2]
                        engine.insert(0, fuel)
                    else:
                        k -= 1
                    if await get_type(['привод'], param2):
                        privod = f'П{param2[k - 1][1:]}'
                except Exception as e:
                    logging.error(f'param2: {e} {param2}')
            engine = f'Двигатель: {" ".join(engine)}' if len(engine) > 0 else ''
            # кол-во владельцев

            owners = soup.select(selector[7])[param].text
            # состояние
            state = f"Cостояние: {' '.join(title[1:])}" if len(title) > 1 else ''
            # картинка:
            img = soup.select(selector[8])[param].get('src')
            if 'https' not in img:
                img = f'https:{img}'
            model = list(filter(lambda x: x != '', [f'Модель: <a href="{site}">{model_car}</a>', year, region, price, mileage,
                                                    body,
                                                    engine,
                                                    kpp,
                                                    privod,
                                                    owners.lower(),  # кол-во владельцев
                                                    state,  # состояние
                                                    f'{fmt.hide_link(img)}'
                                                    ]))
            if await check_target(target, model) or all_results:
                models.append(model)
                if flag:
                    models_s = id_car
                    flag = False
    elif type_selector == 't':
        flag = True
        for m in range(count - 1, -1, -1):
            id_car = soup.find_all('time')[m].get('datetime')
            if end_request != 0:
                if end_request == id_car:
                    break
            message = list(soup.select(selector[0])[m].children)
            model = []
            param = [l.text.split(',' or '.' or ';') for l in message if l.text != '']
            for p in param:
                for j in p:
                    model.append(j)
            model.append(f"{fmt.hide_link(soup.select(selector[1])[m].get('href'))}")
            if await check_target(target, model) or all_results:
                models.append(model)
                if flag:
                    models_s = id_car
                    flag = False
    elif type_selector == 'irr':
        flag = True
        end_r_fix, end_r_oth = '', ''
        if end_request != 0:
            end_r_fix, end_r_oth = end_request.split('; ')
        type_kpp = ('MTA', 'МТ', 'АТ', 'CVT')
        type_kpp_t = dict(zip(type_kpp, ('робот', 'механика', 'автомат', 'вариатор')))
        type_body = ('внедорожник', 'кабриолет', 'компакт-кар', 'кроссовер', 'купе', 'лимузин', 'минивэн', 'пикап',
                     'седан', 'универсал', 'хэтчбек')
        type_fuel = ('бензин', 'газ', 'гибрид', 'дизель', 'электро')
        type_privod = ('задний', 'передний', 'постоянный', 'полный', 'подключаемый', 'полный')
        flag_c = True
        fix_ad = ''
        count_fix_ad = len(soup.find_all(class_='premium'))
        for i in range(count):
            if i == count_fix_ad:
                flag_c = True
            if flag_c:
                model_obj = soup.select(selector[0])[i]
                model_title = model_obj.find_all('a')[0]
                site = model_title.get('href')
                if end_request != 0:
                    if i < count_fix_ad:
                        if end_r_fix == site:
                            fix_ad = site
                            flag_c = False
                            continue
                    else:
                        if end_r_oth == site:
                            break
                model_auto = model_title.text.split('\n')[2]
                year = model_obj.find_all(class_='listing__itemColumn_param1')[0].text.strip()
                year = f"Год: {year}" if year != '' else '-'
                mileage = model_obj.find_all(class_='listing__itemColumn_param2')[0].text.strip()
                if mileage != '' and mileage != 'без пробега' and mileage_f[0] <= int(''.join(mileage.split('км')[0].strip().split())) <= mileage_f[1]:
                    mileage = f"Пробег: {mileage}" if mileage != '' else '-'
                else:
                    continue
                price_s = model_obj.find_all(class_='listing__itemPrice')[0].text.split('\n')[1].strip().split()[:-1]
                if price_f[0] <= int(''.join(price_s)) <= price_f[1]:
                    price = f"<b>Цена: {' '.join(price_s)} руб</b>"
                else:
                    continue
                region = f"Регион: {model_obj.find_all(class_='listing__itemPlace')[2].text}"
                param = model_obj.find_all(class_='listing__itemParameter_subTitle')[0].text.split(', ')
                engine, volume, kpp, power, body, fuel, privod = ['-'] * 7
                if param[0] != '':
                    k = 6
                    engine = []
                    param1 = param[0].split()
                    if '(' not in param1[0] and await get_type(tuple(map(str, range(10))), [param1[0]]):
                        volume = f'{param1[0]} л'
                        engine.append(volume)
                    else:
                        k -= 1
                    if await get_type(type_kpp, param):
                        kpp = f'КПП: {type_kpp_t[param1[k - 5]]}'
                    else:
                        k -= 1
                    if '(' in ' '.join(param1):
                        param1 = [*param1[:k - 4], ' '.join(param1[k - 4:k - 4 + 2])[1:-1], *param1[k - 4 + 2:]]
                        power = param1[k - 4]
                        engine.append(power)
                    else:
                        k -= 1
                    if await get_type(type_body, param1):
                        body = f'Кузов: {param1[k - 3]}'
                    else:
                        k -= 1
                    if len(param1) > 1:
                        param = [*param1, *param[1:]]
                        if await get_type(type_fuel, param):
                            fuel = param[k - 2]
                            engine.insert(0, fuel)
                        else:
                            k -= 1
                        engine = f'Двигатель: {" ".join(engine)}' if len(engine) > 0 else '-'
                        if await get_type(type_privod, param):
                            privod = f'Привод: {param[k - 1]}'
                model = tuple(filter(lambda x: x != '-', [f'Модель: <a href="{site}">{model_auto}</a>', year, region, price, mileage, body,
                                                          engine, kpp, privod]))
                if all_results or await check_target(target, model):
                    if fix_ad == '':
                        fix_ad = site
                    models.append(model)
                    if flag:
                        models_s = f'{fix_ad}; {site}'
                        if i >= count_fix_ad:
                            flag = False
    elif type_selector == 'drom':
        flag = True
        end_r_fix, end_r_oth = '', ''
        if end_request != 0:
            end_r_fix, end_r_oth = end_request.split('; ')
        type_fuel = ('бензин', 'дизель', 'гибрид', 'электро', 'ГБО')
        type_kpp = ('АКПП', 'робот', 'вариатор', 'механика')
        type_privod = ('4WD', 'передний', 'задний')
        count_fix_ad = len(soup.find_all('div', class_='css-bml03l'))
        flag_c = True
        fix_ad = ''
        for i in range(count):
            if i == count_fix_ad:
                flag_c = True
            if flag_c:
                model_select = soup.select(selector[0])[i]
                site = model_select.get('href')
                if end_request != 0:
                    if i < count_fix_ad:
                        if end_r_fix == site:
                            fix_ad = site
                            flag_c = False
                            continue
                    else:
                        if end_r_oth == site:
                            break
                block_param = model_select.find_all(class_='css-13ocj84')[0]
                block_title = block_param.find_all(class_='css-17lk78h')
                if not block_title:
                    continue
                else:
                    block_title = block_title[0]
                model_car, year = block_title.find_all('span')[0].text.split(', ')
                year = f'Год: {year}'
                if block_param.find_all('div', class_='css-o2r31p'):
                    complect = block_param.find_all('div', class_='css-o2r31p')[0].text
                else:
                    complect = '-'
                block_info = block_param.find_all('div', attrs={'data-ftid': 'component_inline-bull-description'})
                engine, volume, power, fuel, kpp, privod, mileage = '-------'
                if block_info:
                    k = 6
                    param = ' '.join(list(map(lambda x: x.text, block_info[0].find_all('span')))).split(', ')
                    param = [*param[0].split('('), *param[1:]]
                    engine_list = []
                    if await get_type([*list(map(str, range(10)))], param) and await check_target(['л'], param):
                        volume = param[k - 6][:-1]
                        engine_list.append(volume)
                    else:
                        k -= 1
                    if await get_type([')'], param):
                        power = param[k - 5][:-2]
                        engine_list.append(power)
                    else:
                        k -= 1
                    if await get_type(type_fuel, param):
                        fuel = param[k - 4]
                        engine_list.insert(0, fuel)
                    else:
                        k -= 1
                    if len(engine_list) > 0:
                        engine = f'Двигатель: {" ".join(engine_list)}'
                    if await get_type(type_kpp, param):
                        kpp = 'КПП: '
                        kpp += param[k - 3] if param[k - 3] != 'АКПП' else 'автомат'
                    else:
                        k -= 1
                    if await get_type(type_privod, param):
                        privod = 'Привод: '
                        privod += param[k - 2] if param[k - 2] != '4WD' else 'полный'
                    else:
                        k -= 1
                    if await get_type(['км'], param):
                        if mileage_f[0]//1000 <= int(''.join(param[k - 1].split('тыс')[0].strip().split())) <= mileage_f[1]//1000:
                            mileage = f'Пробег: {param[k - 1]}' if '<' not in ' '.join(param[k - 1]) else f"Пробег: {' '.join(param[k - 1][1:])}"
                        else:
                            continue
                block_final = model_select.find_all('div', class_='css-1dkhqyq')[0]
                price_s = block_final.find_all('span')[0].text[:-1]
                if price_f[0] <= int(''.join(price_s.split())) <= price_f[1]:
                    price = f"<b>Цена: {price_s}руб</b>"
                else:
                    continue
                region = f"Регион: {block_final.find_all('span', class_='css-1488ad')[0].text}"
                model = tuple(filter(lambda x: x != '-',
                                     (f'Модель: <a href="{site}">{model_car} {complect}</a>', year, region, price, mileage, engine, kpp, privod)))
                if all_results or await check_target(target, model):
                    if fix_ad == '':
                        fix_ad = site
                    models.append(model)
                    if flag:
                        models_s = f'{fix_ad}; {site}'
                        if i >= count_fix_ad:
                            flag = False
    elif type_selector == 'auto':
        flag = True
        end_r_fix, end_r_oth = '', ''
        if end_request != 0:
            end_r_fix, end_r_oth = end_request.split('; ')
        type_kpp = ('Автомат', 'Робот', 'Вариатор', 'Механика')
        type_body = ('внедорожник', 'кабриолет', 'купе', 'лимузин', 'минивэн', 'пикап',
                     'седан', 'универсал', 'хэтчбек', 'лифтбек', 'минивэн', 'фургон',)
        type_fuel = ('Бензин', 'Дизель', 'Гибрид', 'Турбированный', 'Электро', 'Атмосферный', 'Газобаллонное оборудование')
        flag_c = True
        fix_ad = ''
        count_fix_ad = len(soup.select('.IconSvg_vas-icon-top-small'))
        for i in range(count):
            if i == count_fix_ad:
                flag_c = True
            if flag_c:
                model_obj = soup.select(selector[0])[i]
                model_title = model_obj.find_all(class_='ListingItemTitle__link')[0]
                site = model_title.get('href')
                if end_request != 0:
                    if i < count_fix_ad:
                        if end_r_fix == site:
                            fix_ad = site
                            flag_c = False
                            continue
                    else:
                        if end_r_oth == site:
                            break
                model_auto = model_title.text
                year = f"Год: {model_obj.find_all(class_='ListingItem__year')[0].text}"
                mileage_s = model_obj.find_all(class_='ListingItem__kmAge')[0].text
                if mileage_f[0] <= int(''.join(mileage_s.split('км')[0].strip().split())) <= mileage_f[1]:
                    mileage = f"Пробег: {mileage_s}"
                else:
                    continue
                price_s = model_obj.find_all(class_='ListingItemPrice__content')[0].text.split()[:-1]
                if price_f[0] <= int(''.join(price_s)) <= price_f[1]:
                    price = f"<b>Цена: {' '.join(price_s)} руб</b>"
                else:
                    continue
                region = f"Регион: {model_obj.find_all(class_='MetroListPlace_nbsp')[0].text}"
                param_obj = model_obj.find_all(class_='ListingItemTechSummaryDesktop__column')
                params1 = [i.text for i in param_obj[0].find_all(class_='ListingItemTechSummaryDesktop__cell')]
                params1[0] = params1[0].replace('\u2009', '').replace('\xa0', ' ')
                engine, volume, power, fuel, kpp, body = ['-'] * 6
                k = 5
                if params1[0] != '' and len(params1) > 1:
                    engine = []
                    params1 = list(filter(lambda x: x != '', [*params1[0].split('/'), *params1[1:]]))
                    if 'л' in params1[0] and 'л.с.' not in params1[0]:
                        volume = params1[k - 5]
                        engine.append(volume)
                    else:
                        k -= 1
                    if 'л.с.' in ' '.join(params1):
                        power = params1[k - 4]
                        engine.append(power)
                    else:
                        k -= 1
                    if await get_type(type_fuel, params1):
                        fuel = params1[k - 3]
                        engine.insert(0, fuel)
                    else:
                        k -= 1
                    engine = f"Двигатель: {' '.join(engine)}" if len(engine) > 0 else '-'
                    if await get_type(type_kpp, params1):
                        kpp = f'КПП: {params1[k - 2]}'
                    else:
                        k -= 1
                    if await get_type(type_body, params1):
                        body = f'Кузов: {params1[k - 1]}'
                param2 = param_obj[1].find_all(class_='ListingItemTechSummaryDesktop__cell')[0].text
                privod = f'Привод: {param2}' if param2 != '' else '-'
                model = tuple(filter(lambda x: x != '-', [f'Модель: <a href="{site}">{model_auto}</a>', year, region, price, mileage, body,
                                                          engine, kpp, privod]))
                if all_results or await check_target(target, model):
                    if fix_ad == '':
                        fix_ad = site
                    models.append(model)
                    if flag and i >= count_fix_ad:
                        models_s = f'{fix_ad}; {site}'
                        flag = False
    return (models, models_s) if len(models) > 0 else (0, 0)


async def get_end_request(type_site):
    path = f'app/data/{type_site}.txt'
    if exists(path):
        try:
            async with open(path, 'r') as f:
                result = await f.readline()
                return result if result != '' else 0
        except Exception as e:
            logging.error(f'get_end_request:\n{e}: {type_site}')
            return 0
    else:
        return 0


async def set_end_request(type_site, result, old_result):
    path = f'app/data/{type_site}.txt'
    try:
        async with open(path, 'w') as f:
            await f.write(result)
    except Exception as e:
        logging.error(f'set_end_request:\n{e}: {type_site} {result}')
        async with open(path, 'w') as f:
            await f.write(old_result)


async def fetch_url_data(session, url, target, param):
    try:
        async with session.get(url[0]) as response:
            page = await response.text()
            end_request = await get_end_request(url[1])
            models = await scan(page, url[1], tuple(map(lambda x: x.lower(), target.split())), end_request, param)
            if models[0] != 0:
                await set_end_request(url[1], models[1], end_request)
        return models[0]
    except Exception as e:
        logging.error(f'fetch_url_data: {url[0]}: {e} {end_request}')


async def fetch_async(session, message, param):
    tasks = []
    for url in links:
        tasks.append(asyncio.create_task(fetch_url_data(session, url, message, param)))
    return tasks