# gif2fetch

Turn PNG, JPG, GIF and WebP files into colored terminal art, animated if you like, for fastfetch and Linux rices.

## Install

    pipx install .

Needs pipx. For `-f`, also install fastfetch.

## Use

    gif2fetch cat.gif -w 40            # animate, Ctrl+C to stop
    gif2fetch cat.gif -b               # half blocks, sharper
    gif2fetch cat.gif -b -f -l 2       # animate beside fastfetch info, twice
    gif2fetch cat.png -b -o logo.txt   # save a static fastfetch logo

Saving prints the `logo` entry to paste into `config.jsonc`. Use an absolute path there.

Other options: `-H` max rows, `-c true|256|none`, `--chars`, `-i` invert, `-s` speed. See `gif2fetch -h`.

## Limits

- A saved logo is static. Animation needs `-f` or plain playback.
- `-f` takes one snapshot of the fastfetch info, then redraws it beside the frames.
- Art is shrunk to fit the terminal height; long fastfetch output in a short window may still smear.

## Develop

    python -m venv .venv && . .venv/bin/activate
    pip install -e '.[dev]'
    pytest
