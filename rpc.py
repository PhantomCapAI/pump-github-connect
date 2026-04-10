"""Solana RPC helpers for reading account data."""

import struct
import httpx
import base64

from solders.pubkey import Pubkey
from config import SOLANA_RPC_URL


async def get_account_info(pubkey: Pubkey) -> dict | None:
    """Fetch account info from Solana RPC. Returns None if account doesn't exist."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            SOLANA_RPC_URL,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getAccountInfo",
                "params": [
                    str(pubkey),
                    {"encoding": "base64", "commitment": "confirmed"},
                ],
            },
        )
        data = resp.json()
        result = data.get("result", {}).get("value")
        return result


async def get_balance_lamports(pubkey: Pubkey) -> int:
    """Get SOL balance in lamports for an account."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            SOLANA_RPC_URL,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getBalance",
                "params": [str(pubkey), {"commitment": "confirmed"}],
            },
        )
        data = resp.json()
        return data.get("result", {}).get("value", 0)


async def get_token_balance(token_account: Pubkey) -> int:
    """Get SPL token balance (raw amount) for a token account."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            SOLANA_RPC_URL,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTokenAccountBalance",
                "params": [str(token_account)],
            },
        )
        data = resp.json()
        result = data.get("result", {}).get("value")
        if result is None:
            return 0
        return int(result.get("amount", "0"))


def parse_social_fee_pda(account_data_b64: str) -> dict:
    """Parse SocialFeePda account data.

    Layout (after 8-byte discriminator):
      bump: u8
      version: u8
      user_id: string (4-byte len prefix + utf8)
      platform: u8
      total_claimed: u64
      last_claimed: u64
      _reserved: [u8; 128]
    """
    raw = base64.b64decode(account_data_b64)

    offset = 8  # skip anchor discriminator
    bump = raw[offset]
    offset += 1
    version = raw[offset]
    offset += 1

    # string: 4-byte LE length prefix + utf8 data
    str_len = struct.unpack_from("<I", raw, offset)[0]
    offset += 4
    user_id = raw[offset : offset + str_len].decode("utf-8")
    offset += str_len

    platform = raw[offset]
    offset += 1

    total_claimed = struct.unpack_from("<Q", raw, offset)[0]
    offset += 8

    last_claimed = struct.unpack_from("<Q", raw, offset)[0]

    return {
        "bump": bump,
        "version": version,
        "user_id": user_id,
        "platform": platform,
        "total_claimed_lamports": total_claimed,
        "last_claimed_timestamp": last_claimed,
    }


# Rent exemption for a minimal account (~128 bytes)
RENT_EXEMPT_MINIMUM = 890_880  # lamports for ~128 byte account
