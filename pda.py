"""PDA derivation for Pump.fun fee accounts."""

from solders.pubkey import Pubkey

from config import PUMP_FEE_PROGRAM_ID, PUMP_PROGRAM_ID, PUMP_AMM_PROGRAM_ID, PLATFORM_GITHUB


PUMP_FEE_PROGRAM = Pubkey.from_string(PUMP_FEE_PROGRAM_ID)
PUMP_PROGRAM = Pubkey.from_string(PUMP_PROGRAM_ID)
PUMP_AMM_PROGRAM = Pubkey.from_string(PUMP_AMM_PROGRAM_ID)


def social_fee_pda(user_id: str, platform: int = PLATFORM_GITHUB) -> Pubkey:
    """Derive the Social Fee PDA for a GitHub user.

    Seeds: ["social-fee-pda", user_id_bytes, platform_byte, fee_program_id]
    Program: pump_fees (pfeeUxB6jkeY1Hxd7CsFCAjcbHA9rWtchMGdZ6VojVZ)
    """
    pda, _ = Pubkey.find_program_address(
        [
            b"social-fee-pda",
            user_id.encode("utf-8"),
            bytes([platform]),
        ],
        PUMP_FEE_PROGRAM,
    )
    return pda


def creator_vault_pda(creator: Pubkey) -> Pubkey:
    """Derive the creator vault PDA (bonding curve fees).

    Seeds: ["creator-vault", creator_pubkey]
    Program: Pump (6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P)
    """
    pda, _ = Pubkey.find_program_address(
        [b"creator-vault", bytes(creator)],
        PUMP_PROGRAM,
    )
    return pda


def creator_vault_pda_amm(coin_creator: Pubkey) -> Pubkey:
    """Derive the creator vault PDA for PumpSwap AMM.

    Seeds: ["creator_vault", coin_creator_pubkey]
    Program: PumpSwap (pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA)
    """
    pda, _ = Pubkey.find_program_address(
        [b"creator_vault", bytes(coin_creator)],
        PUMP_AMM_PROGRAM,
    )
    return pda
