import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.types import BotCommand
from configparser import ConfigParser
from app.handlers.common import register_handlers_common
from app.handlers.search import register_handlers_search
logger = logging.getLogger(__name__)


async def set_commands(bot: Bot):
    commands = [
        BotCommand(command='/start', description='Запустить'),
        BotCommand(command='/search', description='Начать поиск'),
        BotCommand(command='/stop', description='Остановить')
    ]
    await Bot.set_my_commands(bot, commands=commands)


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    )
    logger.warning('Starting bot')

    config = ConfigParser()
    config.read('config.ini')
    bot = Bot(token=config['BOT']['TOKEN'], parse_mode=types.ParseMode.HTML)
    dp = Dispatcher(bot, storage=MemoryStorage())

    register_handlers_common(dp)
    register_handlers_search(dp)

    await set_commands(bot)
    await dp.start_polling()

if __name__ == '__main__':
    print('Нажмите ctrl+c, чтобы завершить процесс')
    asyncio.run(main())


