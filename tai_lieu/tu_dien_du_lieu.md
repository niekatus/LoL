# csv (Oracle's Elixir)
| col | usage | values e.g |
|-----|-------|-------|
| gameid | to count total matches, each match has different game id | '13057-13057_game_1'
| datacompleteness | differ completed & uncompleted rows | 'partial' & 'complete'
| position | lanes players choose (total 5 lanes each team) | top, jng, mid, bot, sup
| champion | names of champions | Sion, Wukong, Ahri, Yunara, etc.
| ban | each team has 5 ban slots | 5 champions names (no duplicates)
| pick | each team has 5 picks | 5 champion names (no duplicates)
| result | 0 = failure ; 1 = victory | 0, 1

# json (Data dragon)
- type: champion
- version: patch version
- data:
    - champion name
        - id
        - key
        - name
        - title <!-- unimportant -->
        - blurb <!-- unimportant -->
        - info <!-- unimportant -->
            - attack
            - defense
            - magic
            - difficulty
        - image <!-- unimportant -->
        - tags (show classes of champions, one champ can be in either class or both)
            - tag 1: Fighter, Mage, Marksman, Tank, Support, Assassin 
            - tag 2: might be None or different from tag 1
        - partype <!-- unimportant -->
        - stats: <!-- unimportant -->
            - hp
            - attack damage
            - ...

*keep data/champion name, id, key, name, tags*

# notes
- ban slots count from `ban1` to `ban5` on row where `position = "team"`.
- champions with 2 tags are counted as two