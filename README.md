# jainojas.com

Hand-written static HTML, one stylesheet, about two hundred lines of
JavaScript. No framework and nothing to install. Served by GitHub Pages
from `main`, with Cloudflare in front.

## Files

```
index.html      Home: who I am, recent writing, some of the work
writing.html    Every essay, note and poem, by date
work.html       Everything built, with what did not work
cv.html         About: the plain record
reading.html    Books and essays
puzzles.html    Math puzzles with click-to-reveal solutions
quotes.html     Quotes
contact.html    A mailto form
posts/          One file per essay
notes/          One file per technical note
poems/          One file per poem
404.html        Shown for any address that does not exist
1729.html       Not linked from anywhere. See the browser console.
style.css       All the styling
site.js         The sand plate, the light switch, the hidden things
counter.js      Writes the visit count into the footer
counter/        The Cloudflare Worker behind the visit count
tools/stamp.py  Keeps the head, rail and footer identical on every page
```

Old addresses (`projects.html`, `writings.html`, `essays.html`, `notes.html`
and so on) are small redirect files, so old links still work.

## Changing the navigation or footer

Edit `NAV`, `RAIL` or `FOOT` in `tools/stamp.py`, then run:

```
python3 tools/stamp.py
```

It rewrites the shared parts of every page and leaves each page's own
content (everything inside `<main>`) alone. Bump `VERSION` there when
`style.css` or `site.js` change, so browsers fetch the new copy.

## Adding an essay

1. Copy `_template-post.html` to `posts/my-essay.html` and write it.
2. Run `python3 tools/stamp.py`.
3. Add one line to the list in `writing.html` (and `index.html` if it
   should show on the home page).

## Previewing

```
python3 -m http.server 8000
```

then open http://localhost:8000. The visit count will not show locally
because the Worker only answers jainojas.com.

## The visit counter

`counter/worker.js` counts people and bots separately and keeps a
per-country tally. Deploy with `cd counter && npx wrangler deploy`.
