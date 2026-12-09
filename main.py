#!/usr/bin/env python3

import logging

import handlers

logger = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)

def main():
    handlers.pipeServer()

if __name__ == "__main__":
    main()
