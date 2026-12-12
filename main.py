#!/usr/bin/env python3

import asyncio

import handlers


def main():
    asyncio.run(handlers.pipeServer())

if __name__ == "__main__":
    main()
