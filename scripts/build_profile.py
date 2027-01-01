#!/usr/bin/env python3
"""Generate profile.json, profile.md and llms.txt from index.html.

The page is the single source of content. These files give AI agents and other
clients that do not run JavaScript the same data as the Raw view. The output must
match buildProfile and buildMarkdown in index.html.

Usage: python3 scripts/build_profile.py
"""
import json
from html.parser import HTMLParser
from pathlib import Path

# Public address of the site. Update it if the repository is renamed.
SITE = 'https://bharathvramachandran.github.io/bharath-v-ramachandran.github.io/'
ROOT = Path(__file__).resolve().parent.parent
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class Node:
    def __init__(self, tag, attrs=()):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []

    @property
    def text(self):
        return ''.join(child if isinstance(child, str) else child.text for child in self.children)

    def find_all(self, tag=None, cls=None, **attrs):
        for child in self.children:
            if isinstance(child, str):
                continue
            if ((tag is None or child.tag == tag)
                    and (cls is None or cls in (child.attrs.get('class') or '').split())
                    and all(child.attrs.get(name) == value for name, value in attrs.items())):
                yield child
            yield from child.find_all(tag, cls, **attrs)

    def find(self, *args, **attrs):
        """Return the first match, or stop, so that missing content is never published silently."""
        match = next(self.find_all(*args, **attrs), None)
        if match is None:
            raise SystemExit(f'index.html: no element matches {args} {attrs}. Nothing was written.')
        return match


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Node('root')
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def text(node):
    return node.text.strip()


def build_profile(page):
    posts = [{
        'title': text(post.find('h2')),
        'published': post.attrs['data-published'],
        'topics': post.attrs['data-topics'],
        'summary': text(post.find(cls='summary')),
        'link': f"{SITE}#{post.attrs['id']}",
    } for post in sorted(page.find_all(cls='post'), key=lambda post: post.attrs['data-published'], reverse=True)]
    return {
        'name': text(page.find(id='name')),
        'summary': text(page.find(id='summary')),
        'location': text(page.find(id='location')),
        'experience': [{
            'role': text(job.find(cls='role')),
            'company': text(job.find(cls='company')),
            'period': text(job.find(cls='period')),
            'highlights': [text(item) for item in job.find_all('li')],
        } for job in page.find_all(cls='job')],
        # Logos contain letters of their own, so only the text after the logo is the name.
        'skills': {
            group.attrs['data-skills']: [
                [child for child in item.children if isinstance(child, str)][-1].strip()
                for logos in group.find_all(cls='logos') for item in logos.find_all('li')]
            for group in page.find_all() if 'data-skills' in group.attrs
        },
        'education': {
            'degree': text(page.find(id='degree')),
            'college': text(page.find(id='college')),
            'CGPA': text(page.find(id='cgpa')),
            'certificates': [f"{item.children[0].strip()} ({text(item.find('span'))})"
                             for item in page.find(cls='certificates').find_all('li')],
        },
        **({'blog': posts} if posts else {}),
        'contact': {
            'email': text(page.find(id='email')),
            'linkedin': page.find(id='linkedin').attrs['href'],
            'x': page.find(id='x').attrs['href'],
        },
        'projects': {'status': 503, 'message': text(page.find(cls='pending').find('h3'))},
    }


def build_markdown(profile):
    def bullets(items):
        return '\n'.join(f'- {item}' for item in items)

    def title(name):
        return name[0].upper() + name[1:]

    def joined(value):
        return ', '.join(value) if isinstance(value, list) else value

    contact = profile['contact']
    parts = [f"# {profile['name']}", profile['summary'],
             bullets([profile['location'], contact['email'], contact['linkedin'], contact['x']]),
             '## Experience']
    for job in profile['experience']:
        parts += [f"### {job['role']}, {job['company']}", job['period'], bullets(job['highlights'])]
    parts += [
        '## Skills',
        bullets(f'**{title(group)}:** {joined(items)}' for group, items in profile['skills'].items()),
        '## Education',
        bullets(f'**{title(term)}:** {joined(value)}' for term, value in profile['education'].items()),
    ]
    if 'blog' in profile:
        parts += ['## Blog', bullets(f"[{post['title']}]({post['link']}), {post['published']}: {post['summary']}"
                                     for post in profile['blog'])]
    parts += ['## Projects', profile['projects']['message']]
    return '\n\n'.join(parts)


def build_llms(profile):
    parts = [
        f"# {profile['name']}", f"> {profile['summary']}",
        '## Profile',
        f'- [Profile in Markdown]({SITE}profile.md): experience, skills, education and contact details\n'
        f'- [Profile in JSON]({SITE}profile.json): the same data, structured']
    if 'blog' in profile:
        parts += ['## Blog', '\n'.join(
            f"- [{post['title']}]({post['link']}): {post['summary']}" for post in profile['blog'])]
    return '\n\n'.join(parts)


def main():
    builder = TreeBuilder()
    builder.feed((ROOT / 'index.html').read_text(encoding='utf-8'))
    profile = build_profile(builder.root)
    outputs = {
        'profile.json': json.dumps(profile, indent=2, ensure_ascii=False),
        'profile.md': build_markdown(profile),
        'llms.txt': build_llms(profile),
    }
    for name, content in outputs.items():
        (ROOT / name).write_text(content + '\n', encoding='utf-8')
        print(f'Wrote {name}')


if __name__ == '__main__':
    main()
