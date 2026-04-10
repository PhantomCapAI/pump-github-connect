"""pump-github-connect — PumpFun fee dashboard for GitHub-linked creators."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import PORT, PLATFORM_GITHUB
from pda import social_fee_pda, creator_vault_pda
from rpc import (
    get_account_info,
    get_balance_lamports,
    parse_social_fee_pda,
    RENT_EXEMPT_MINIMUM,
)

app = FastAPI(title="pump-github-connect", docs_url=None, redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

LAMPORTS_PER_SOL = 1_000_000_000


@app.get("/health")
async def health():
    return {"status": "ok", "service": "pump-github-connect"}


@app.get("/fees/{github_username}")
async def get_fees(github_username: str):
    """Check pending and claimed fees for a GitHub username.

    Derives the Social Fee PDA from the GitHub username and reads
    on-chain state: pending balance, total claimed, last claim time.
    """
    username = github_username.lower().strip()
    pda = social_fee_pda(username)

    # Check if the Social Fee PDA exists on-chain
    account = await get_account_info(pda)

    if account is None:
        return {
            "github_username": username,
            "social_fee_pda": str(pda),
            "exists": False,
            "pending_sol": 0,
            "total_claimed_sol": 0,
            "last_claimed_timestamp": 0,
            "message": "No Social Fee PDA found. This GitHub user has no configured fee shares, or the PDA hasn't been created yet.",
        }

    # Parse the account data
    account_data_b64 = account["data"][0]
    parsed = parse_social_fee_pda(account_data_b64)

    # Pending fees = account lamports - rent exempt minimum
    balance = account.get("lamports", 0)
    pending_lamports = max(0, balance - RENT_EXEMPT_MINIMUM)

    return {
        "github_username": username,
        "social_fee_pda": str(pda),
        "exists": True,
        "pending_lamports": pending_lamports,
        "pending_sol": round(pending_lamports / LAMPORTS_PER_SOL, 9),
        "total_claimed_lamports": parsed["total_claimed_lamports"],
        "total_claimed_sol": round(
            parsed["total_claimed_lamports"] / LAMPORTS_PER_SOL, 9
        ),
        "total_earned_lamports": pending_lamports + parsed["total_claimed_lamports"],
        "total_earned_sol": round(
            (pending_lamports + parsed["total_claimed_lamports"]) / LAMPORTS_PER_SOL, 9
        ),
        "last_claimed_timestamp": parsed["last_claimed_timestamp"],
        "pda_version": parsed["version"],
        "claim_url": "https://pump.fun",
        "note": "Claims must be made through pump.fun — the social_claim_authority is controlled by their backend.",
    }


@app.get("/dashboard/{github_username}")
async def dashboard(github_username: str):
    """Full dashboard for a GitHub-linked PumpFun creator.

    Shows: total earned, pending, claimed, and claim instructions.
    """
    username = github_username.lower().strip()
    pda = social_fee_pda(username)

    account = await get_account_info(pda)

    if account is None:
        return {
            "github_username": username,
            "social_fee_pda": str(pda),
            "status": "not_found",
            "summary": {
                "total_earned_sol": 0,
                "pending_sol": 0,
                "claimed_sol": 0,
            },
            "how_to_setup": (
                "To receive PumpFun creator fees via GitHub:\n"
                "1. Token creator calls createSharingConfigWithSocialRecipients "
                "with your GitHub username\n"
                "2. A Social Fee PDA is created on-chain for your username\n"
                "3. Fees accumulate in the PDA as trades happen\n"
                "4. Claim at pump.fun (only their backend can authorize claims)"
            ),
        }

    account_data_b64 = account["data"][0]
    parsed = parse_social_fee_pda(account_data_b64)

    balance = account.get("lamports", 0)
    pending_lamports = max(0, balance - RENT_EXEMPT_MINIMUM)
    claimed = parsed["total_claimed_lamports"]
    earned = pending_lamports + claimed

    return {
        "github_username": username,
        "social_fee_pda": str(pda),
        "status": "active",
        "summary": {
            "total_earned_sol": round(earned / LAMPORTS_PER_SOL, 9),
            "pending_sol": round(pending_lamports / LAMPORTS_PER_SOL, 9),
            "claimed_sol": round(claimed / LAMPORTS_PER_SOL, 9),
        },
        "details": {
            "total_earned_lamports": earned,
            "pending_lamports": pending_lamports,
            "claimed_lamports": claimed,
            "last_claimed_timestamp": parsed["last_claimed_timestamp"],
            "pda_balance_lamports": balance,
            "rent_exempt_lamports": RENT_EXEMPT_MINIMUM,
        },
        "claim": {
            "url": "https://pump.fun",
            "note": "Social fee claims require pump.fun's social_claim_authority signer. Use their web or mobile app.",
        },
    }


@app.get("/lookup/{github_username}")
async def lookup_pda(github_username: str):
    """Simple PDA lookup — returns the derived address without querying on-chain."""
    username = github_username.lower().strip()
    pda = social_fee_pda(username)
    return {
        "github_username": username,
        "social_fee_pda": str(pda),
        "platform": "github",
        "fee_program": "pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ",
    }
