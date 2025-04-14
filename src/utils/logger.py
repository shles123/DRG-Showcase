import logging

class InMemoryHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.logs = []

    def emit(self, record):
        log_entry = self.format(record)
        self.logs.append(log_entry)

    def reset(self):
        self.logs.clear()


in_memory_handler = InMemoryHandler()
in_memory_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
