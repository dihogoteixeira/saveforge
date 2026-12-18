<p align="center"><img src="assets/icon-128.png" alt="" width="96"></p>
<h1 align="center">SaveForge</h1>

<p align="center">A free, open-source save editor for GTA VI story mode on PS5 (and, experimentally, Xbox), running on your own computer.</p>

> **SaveForge is a modified, unofficial version of Save Garage.** It is not the official Save Garage and is not made,
> checked or supported by NotHGM. Please don't report SaveForge problems to the Save Garage project; open an issue
> here instead.
>
> Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
>
> If you like the original project, you can support it at https://savegarage.dev/support.

## What it does

Everything Save Garage does: it edits your GTA VI story save, which goes from your PS5 to your computer with the console's
own Data Transfer and back again, with no jailbreak. GarlicSaves decrypts and re-encrypts the save.

- Money, ammo and guns, consumables, 90 stats, the 100% checklist
- Garage and cars (40 spots, 334 models, plates, trunks, 3D car editor, share codes)
- Wardrobe and outfits (about 4,800 items, 3D outfit editor, share codes), NPC swap, body sliders
- World: time of day, health and armour, map fog, skills; teleport (experimental)
- Several saves at once, another account on the same PS5, backups and "put the originals back"
- 14+ languages

The original project's full documentation is in [docs/UPSTREAM-README.md](docs/UPSTREAM-README.md).
For developers: how the code is organised, where SaveForge's own parts live and how to merge the original's updates is in [docs/SAVEFORGE.md](docs/SAVEFORGE.md).

## What SaveForge adds or changes

| Change | Status |
| --- | --- |
| **Bodybuilder preset** in Body sliders: every muscle control at its maximum, a lean belly and broad shoulders, chest and arms | Experimental, not tested on a PS5 |
| **Bodybuilder build** for Jason: the base body type the game's muscular characters use (Manny Muscles, Big Mike, Lance the Dancer) | Experimental, not tested on a PS5 |
| **Real estate** in the Garage: every property in one list, including the story safehouses, given in one click | Experimental, not tested on a PS5 |
| **Jason's first safehouse** (chapter 1) offered back | Experimental; the house in the world follows the story's progress, so the game may not show it |
| New name and logo; no donation, VIP or official-Discord links | |
| Updates checked against this repository's releases | |
| Save Garage's backup decrypt service (savegarage.dev) is not used: it only answers official Save Garage releases | |

The 3D views (outfit editor, View in 3D, the Garage's 3D editor) use the models the Save Garage project hosts at
savegarage.dev. They load in SaveForge today, but that site serves them for official Save Garage releases and can stop
answering other copies at any time; the 3D views then turn off and everything else keeps working.

Keep a backup of your save before you try anything experimental. Every edit can be undone with "Put the originals
back".

## Run it from source

You need Python 3.10 or newer and `curl`.

```bash
git clone https://github.com/dihogoteixeira/saveforge.git
cd saveforge
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python engine/main.py
```

Then open http://127.0.0.1:7283 in your browser. See [docs/UPSTREAM-README.md](docs/UPSTREAM-README.md) for the PS5
steps (Connect, Sign in, Pair, Download, Edit, Send back).

## Run it on a home server (k8s)

SaveForge can run on a server on the same home network as the PS5, reached from the internet through a Cloudflare
tunnel and guarded by a token. Every push to `main` builds the image and deploys it. See
[deploy/README.md](deploy/README.md) (in Portuguese).

## Licence

GNU GPL v3 with the additional terms in [NOTICE](NOTICE), which this fork keeps. GTA VI artwork © Rockstar Games.
SaveForge is a fan-made tool, not made, approved or endorsed by Rockstar Games, Take-Two Interactive or Sony.
