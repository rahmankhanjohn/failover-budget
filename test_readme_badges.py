import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit


REPOSITORY = 'rahmankhanjohn/failover-budget'
README = Path(__file__).with_name('README.md')
IMAGE_MARKDOWN = re.compile(r'!\[([^\]\n]*)\]\(\s*<?([^\s)<>]+)>?[^)\n]*\)')
NON_SHIELDS_BADGES = {
    'Tests': f'https://github.com/{REPOSITORY}/actions/workflows/test.yml/badge.svg',
    'XERJ Corpus Hub contributor': 'https://hub.xerj.org/contributors/rahmankhanjohn/badge.svg',
    'Setup manual': f'https://gitmanual.com/{REPOSITORY}/badge.svg',
}
GITHUB_SHIELDS_PATH = re.compile(
    r'/github/(?:stars|last-commit|issues-search|discussions|issues-pr|issues|downloads)/'
    + re.escape(REPOSITORY) + r'(?:/[^/]+)*'
)


class TestReadmeBadges(unittest.TestCase):
    """Badge markdown must point at image endpoints, not repository pages.

    GitHub itself does not serve a social or last-commit badge image from the
    repository URL. Those URLs return HTML, so GitHub renders the alt text
    instead of a badge. The shields.io GitHub endpoints return real SVG.
    """

    def test_dynamic_badges_point_at_shield_image_endpoints(self):
        text = README.read_text(encoding='utf-8')
        cases = {
            'GitHub stars': 'https://img.shields.io/github/stars/'
                            'rahmankhanjohn/failover-budget?style=social',
            'Last commit': 'https://img.shields.io/github/last-commit/'
                           'rahmankhanjohn/failover-budget/main',
        }
        for label, expected in cases.items():
            with self.subTest(label=label):
                pattern = r'!\[{0}\]\((?P<url>[^)]+)\)'.format(re.escape(label))
                match = re.search(pattern, text)
                self.assertIsNotNone(
                    match, 'README.md has no image markdown for %s' % label
                )
                url = match.group('url')
                self.assertTrue(
                    url.startswith('https://img.shields.io/'),
                    '%s badge points at %s, which is not a shields.io image'
                    % (label, url),
                )
                self.assertEqual(
                    url, expected,
                    '%s badge URL is %s, expected the shields.io GitHub endpoint %s'
                    % (label, url, expected),
                )
    def test_all_readme_badges_point_at_image_endpoints(self):
        images = IMAGE_MARKDOWN.findall(README.read_text(encoding='utf-8'))
        self.assertTrue(images, 'No inline badge images found in README.md')
        self.assertFalse(
            NON_SHIELDS_BADGES.keys() - {label for label, _ in images},
            'A workflow, contributor, or setup manual badge is missing from README.md',
        )
        for label, url in images:
            with self.subTest(label=label, url=url):
                if label in NON_SHIELDS_BADGES:
                    self.assertEqual(url, NON_SHIELDS_BADGES[label])
                    continue
                endpoint = urlsplit(url)
                self.assertTrue(
                    endpoint.scheme == 'https'
                    and endpoint.netloc == 'img.shields.io'
                    and (
                        re.fullmatch(r'/badge/[^/]+', endpoint.path)
                        or GITHUB_SHIELDS_PATH.fullmatch(endpoint.path)
                    ),
                    f'{label!r}: use a Shields image endpoint, not a page URL: {url}',
                )
