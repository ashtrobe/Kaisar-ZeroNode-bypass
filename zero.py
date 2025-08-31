import aiohttp
import asyncio
import brotli
import gzip
import re


BALANCE_URL = "https://zero-api.kaisar.io/user/balances?symbol=point"
SPIN_URL = "https://zero-api.kaisar.io/lucky/spin"
CONVERT_URL = "https://zero-api.kaisar.io/lucky/convert"

timeout = aiohttp.ClientTimeout(total=10)

def get_headers(token):
    return {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br",
        "authorization": f"Bearer {token.strip()}",
        "content-type": "application/json",
        "origin": "https://zero.kaisar.io",
        "referer": "https://zero.kaisar.io/",
        "user-agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Mobile Safari/537.36",
    }

async def decode_response(resp):
    raw_data = await resp.read()
    encoding = resp.headers.get("content-encoding", "")
    try:
        if "br" in encoding:
            raw_data = brotli.decompress(raw_data)
        elif "gzip" in encoding:
            raw_data = gzip.decompress(raw_data)
    except:
        pass
    return raw_data.decode("utf-8", errors="ignore")

async def is_token_valid(session, headers):
    try:
        async with session.get(BALANCE_URL, headers=headers) as resp:
            return resp.status == 200
    except:
        return False

async def check_balance(session, headers, name):
    try:
        async with session.get(BALANCE_URL, headers=headers) as resp:
            decoded = await decode_response(resp)
            match = re.search(r'"balance":"?([\d.]+)"?', decoded)
            if match:
                balance = float(match.group(1))
                print(f"[{name}] Balance: {balance}")
                return balance
            return None
    except:
        return None

async def buy_ticket(session, headers, count, name):
    try:
        for _ in range(count):
            await session.post(CONVERT_URL, headers=headers, json={})
        print(f"[{name}] Bought {count} tickets.")
    except Exception as e:
        print(f"[{name}] Ticket buying error: {e}")

async def spin(session, headers):
    try:
        async with session.post(SPIN_URL, headers=headers, json={}) as resp:
            return resp.status
    except:
        return None

async def worker(token, target, name):
    headers = get_headers(token)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        if not await is_token_valid(session, headers):
            print(f"[{name}] Invalid token. Skipping.")
            return

        while True:
            balance = await check_balance(session, headers, name)
            if balance is None:
                print(f"[{name}] Failed to fetch balance. Retry...")
                await asyncio.sleep(5)
                continue

            if balance >= target:
                print(f"[{name}] Target reached! Done.")
                break

            if balance >= 300:
                tickets = int(balance // 300)
                await buy_ticket(session, headers, min(tickets, 1), name)
            else:
                print(f"[{name}] Not enough for ticket. Waiting...")
                await asyncio.sleep(5)
                continue

            results = await asyncio.gather(*[spin(session, headers) for _ in range(500)])
            spins = sum(1 for r in results if r == 200)
            print(f"[{name}] Spins success: {spins}")
            await asyncio.sleep(1)

async def main():
    print("Paste all your tokens line by line. End with an empty line:")
    tokens = []
    while True:
        token = input()
        if not token.strip():
            break
        tokens.append(token.strip())

    if not tokens:
        print("No tokens provided.")
        return

    target = float(input("Enter target points: "))
    tasks = [
        worker(token, target, f"Acc{i+1}")
        for i, token in enumerate(tokens)
    ]
    await asyncio.gather(*tasks)

asyncio.run(main())
