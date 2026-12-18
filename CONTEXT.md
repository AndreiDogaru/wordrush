# Domain vocabulary

The words used in code and conversation. One or two lines each. When a milestone adds or changes a term, update it here in the same pull request.

- **Room**: where friends gather to play and chat. Created by one player, joined by link with a room code.
- **Room code**: the short, unguessable code that identifies a room: 10 characters without look-alikes.
- **Room link**: the address to share, the public address followed by `/r/<room code>`.
- **Player**: someone in a room, known by a nickname and a player token. Belongs to one room. Nicknames are unique among the room's players who haven't left, ignoring case and surrounding spaces.
- **Join order**: the order players joined a room in. Each player has a join number (1 for the creator) that is never reused, even after they leave.
- **Player token**: the secret a player's browser keeps to prove who they are, sent as a bearer token. Only its hash is stored. It stops working when its player leaves.
- **Host**: the player who can start games. The room's creator, until they leave or stay disconnected for 2 minutes. Then the next player in join order who hasn't left. A room everyone left has no host until someone joins.
- **Connected / disconnected**: whether a player has a live connection. Disconnecting keeps their place.
- **Leaving**: deliberately quitting a room. Final for the current game. The player is remembered but no longer counts towards the 8-player limit; coming back means joining again as a new player.
- **Game**: 5 rounds played by a room's players, ending with final scores.
- **Round**: 60 seconds in which everyone finds words from the same 9 letters, followed by a 10-second pause showing the results.
- **Letters**: a round's 9 letters, a shuffled word from the word list.
- **Word list**: the English words that count as valid.
- **Submission**: a word a player sends during a round, accepted or rejected with a reason.
- **Score**: a word's points: its length minus 2, doubled if only one player found it that round.
- **Chat message**: plain text a player sends to their room, up to 500 characters.
- **System line**: a chat line written by the app about a room event, such as someone joining.
- **Clock**: where domain code gets the time, so tests can control it.
