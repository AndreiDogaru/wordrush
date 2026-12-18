# 4. Room codes and player tokens

Date: 2026-12-18. Status: accepted.

## Context

The design leaves the room code format open, within one rule: nobody can guess a code. Players have no accounts. A random token proves who they are, and only its hash is stored.

## Decision

- **Room codes** are 10 characters drawn with `secrets.choice` from 31 digits and lowercase letters, leaving out the look-alikes `0`, `o`, `1`, `l` and `i`. That is about 50 bits, so nobody can guess a code, and a code read aloud or typed on a phone comes out right.
- **Room links** are `PUBLIC_URL` followed by `/r/<code>`. They're short to share and kept apart from the API's `/rooms/...` routes.
- **Player tokens** come from `secrets.token_urlsafe(32)`: 256 bits written in 43 URL-safe characters. The token is returned once, on creating or joining a room. After that the client sends it as `Authorization: Bearer <token>`.
- **Only the token's SHA-256 hash is stored**, under a unique index, so a token is looked up straight from its hash. A fast hash is safe here, unlike for passwords, because the token is already fully random: there's no shorter list of likely tokens to try.
- **A token belongs to one player in one room.** It stops working once its player leaves. Coming back means joining again, as a new player with a new token.
- **Answers:** 404 when the room doesn't exist, and 401 with `WWW-Authenticate: Bearer` when the token is missing, wrong, from another room, or from a player who left. Revealing that a room exists costs nothing, because codes can't be guessed.

## Consequences

- A lost token can't be recovered. The player joins again under a new identity. Milestone 8 (reconnecting) relies on the browser keeping its token.
- A new code isn't checked against existing ones before it's used. A clash would fail the unique constraint and answer 500. At 50 bits, that is too unlikely to need a retry.
