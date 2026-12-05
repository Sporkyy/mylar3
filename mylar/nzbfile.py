#  This file is part of Mylar.
#
#  Mylar is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  Mylar is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with Mylar.  If not, see <http://www.gnu.org/licenses/>.

# Checks for downloaded NZBs and cleanup of the cached copies

import html
import os
import re

from mylar import logger

# Enough of the start to reach the root element past the DOCTYPE
HEAD_BYTES = 4096
MAX_REASON = 200
NEWZNAB_ERROR = re.compile(r'<error\b[^>]*\bdescription\s*=\s*(["\'])(.*?)\1', re.I | re.S)


def nzb_problem(status_code, content):
    """Return None if the response is an NZB, or a short reason it is not"""
    head = (content or b'')[:HEAD_BYTES].decode('utf-8', 'replace')
    # Prefer the indexer's own error description over the status code
    error = NEWZNAB_ERROR.search(head)
    if error:
        reason = html.unescape(error.group(2)).strip() or 'indexer error'
        return reason[:MAX_REASON]
    if status_code != 200:
        return 'HTTP %s from the indexer' % status_code
    if '<nzb' not in head.lower():
        return 'not an NZB (%d bytes)' % len(content or b'')
    return None


def remove_cached_nzb(path):
    """Delete an NZB the download client has accepted"""
    try:
        os.remove(path)
    except FileNotFoundError:
        return
    except OSError as e:
        logger.warn('Could not remove the cached NZB %s: %s' % (path, e))
        return
    logger.info('Removed the cached NZB %s' % path)
