# Publishing on GitHub Pages

## In plain words

- A **repository** is a folder on GitHub that keeps every earlier version of its files.
- **GitHub Pages** shows the files of a repository as a website. The repository is the storage, Pages is the shop window.
- The page gets the address `https://<account>.github.io/<repository>/`. The name of the repository becomes part of the address, so choose it with the author; changing it later breaks every link already shared.

Explain this to an author who has not used GitHub, before asking for the go-ahead.

## Before anything becomes public

Ask, and name what will be public: the repository name, the address, and that anyone can read the page and its history. Then check:

- `check_text.py` and `check_page.py` pass, and the pictures in `shots/` were looked at.
- `site/` holds only the page, its images and its font. Drafts, notes, recordings and `refs.tsv` stay on this computer.
- The author name, the date and the line about personal opinions are as the author wants them. An employer may have its own rules for publishing; remind the author once.
- `url:` in `post.md` is the future address. Build again after setting it.

## First time

Needs the [GitHub CLI](https://cli.github.com) (`gh`), logged in by the author (`gh auth login`, which they run themselves).

In the folder of the post:

```bash
cd site
git init -b main
git config user.name "$(gh api user --jq .login)"
git config user.email "$(gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"')"
git add -A
git status --short
```

The mail address is the one that GitHub offers instead of a private one. Read the list that the last command prints: only the page and its files. Then:

```bash
git commit -m "Publish: <title>"
gh repo create <repository> --public --source . --push --description "<one sentence>"
gh api -X POST "repos/{owner}/{repo}/pages" -f "source[branch]=main" -f "source[path]=/"
gh repo edit --homepage "https://<account>.github.io/<repository>/"
cd ..
```

The first build takes a minute or two. Then, again in the folder of the post, compare the address with the local files:

```bash
python3 scripts/check_page.py https://<account>.github.io/<repository>/ --same site --shots live
```

Open the pictures in `live/`, and ask the author to open the address on a phone.

## Correcting a published post

1. Change `post.md`, run the pipeline from step 2, build with `--site site`.
2. In `site/`: `git diff --stat`, then `git add -A && git commit -m "Fix: <what>" && git push`.
3. Back in the folder of the post: wait half a minute, compare again. A browser may show the old page until it is reloaded.

Tell the author what changed. A correction of a fact deserves a line in the post itself.

## Things that go wrong

| What you see | Why |
|---|---|
| 404 at the address | the first build is not finished, or Pages is not switched on for branch `main`, folder `/` |
| a feed shows no picture | `url:` or `preview:` is missing, or the feed kept an older copy. LinkedIn reads the page again with its Post Inspector |
| files that start with `_` are missing | `.nojekyll` is not in the repository; `build_page.py --site` writes it |
| `git push` asks for a password | git does not know the login of `gh` yet: the author runs `gh auth setup-git` once |
| push is refused because of a file size | GitHub takes no file over 100 MB. Put a film on a video site and link it |

To take a post offline, delete the repository or switch Pages off in its settings. Copies made by search engines and feeds stay for a while.
