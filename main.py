import logging
from core.config import Config, get_platform
from core.input import KeySequence, KeyListener
from core.farmer import Farmer
from core.update import Update
from core.network import Network
from core.process import Process
from core.logger import setup_logger
from ui.interface import Interface
from ui.api import Api
from ui.app import run_app, shutdown

if __name__ == '__main__' and get_platform():
    setup_logger()
    logger = logging.getLogger('bothalla')
    config = Config()
    process = Process(config)
    holder = {}
    farmer = None
    interface = Interface(config.settings, is_running=lambda: bool(farmer and farmer.running))
    update = Update(config)
    network = Network(config, process)
    keyseq = KeySequence(process, interface)
    farmer = Farmer(process, interface, keyseq, network)
    farmer.set_on_stop_callback(lambda: interface.run_button_update(farmer.running))
    api = Api(config, interface, process, keyseq, farmer, update, KeyListener(), lambda: holder.get('window'))

    if interface.get('auto_launch'):
        logger.info('auto_launch enabled, launching brawlhalla')
        import threading
        threading.Thread(target=api.launch_game, daemon=True).start()

    logger.info('startup completed')
    run_app(config, interface, api, farmer, lambda: shutdown(config, farmer, keyseq, process), holder)
    logger.info('bothalla closed')
