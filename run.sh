#!/bin/bash
cd /root/discord-shop-bot
while true; do
    python main.py
    echo "Bot crashed at $(date). Restarting in 5 seconds..."
    sleep 5
done
