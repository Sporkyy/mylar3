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

# Moving a series folder when its year changes

import os
import re
import shutil

from mylar import logger

# Mylar's year for a series that ComicVine has no date for yet
PLACEHOLDER_YEAR = '2099'

# Folder format pieces: a year, a bracketed field, a field, a run of spaces, or one character
FORMAT_PIECE = re.compile(r'[(\[]\$Year[)\]]|\$VolumeY|\$Year|[(\[]\$[A-Za-z]+[)\]]|\$[A-Za-z]+| +|.', re.S)


def _year(value):
    value = str(value or '').strip()
    return value if re.fullmatch(r'\d{4}', value) else None


def _format_pattern(destination, folder_format, space):
    """Regex for a series folder, with a group at each year and any text for other fields"""
    pieces = []
    for piece in FORMAT_PIECE.findall(folder_format):
        if piece in ('($Year)', '[$Year]'):
            pieces.append(re.escape(piece[0]) + r'(\d{4})' + re.escape(piece[-1]))
        elif piece == '$VolumeY':
            pieces.append(r'[Vv](\d{4})')
        elif piece == '$Year':
            pieces.append(r'(\d{4})')
        elif piece[0] in '([' and piece[1:2] == '$':
            # Mylar drops the brackets when the field is empty
            pieces.append('(?:' + re.escape(piece[0]) + r'[^/]*?' + re.escape(piece[-1]) + ')?')
        elif piece.startswith('$'):
            pieces.append(r'[^/]*?')
        elif piece.startswith(' '):
            pieces.append('(?:' + re.escape(space) + ')*')
        else:
            pieces.append(re.escape(piece))
    return re.escape(destination.rstrip('/\\')) + '/' + ''.join(pieces)


def _year_spans(location, destination, folder_format, space):
    """Return the years in the folder path and where each one sits"""
    match = re.fullmatch(_format_pattern(destination, folder_format, space), location)
    if not match or not match.groups():
        return [], []
    count = len(match.groups())
    return list(match.groups()), [match.span(i) for i in range(1, count + 1)]


def year_move_target(location, destination, folder_format, old_year, new_year, space=' '):
    """Return where the series folder belongs after a year change, or None to leave it"""
    new_year = _year(new_year)
    if not location or not destination or not folder_format or new_year in (None, PLACEHOLDER_YEAR):
        return None
    location = location.rstrip('/\\')
    years, spans = _year_spans(location, destination, folder_format, space)
    if not years or set(years) == {new_year}:
        return None
    # Older mismatches stay put; a folder moves only if it has the old year, the
    # placeholder, or already has the new year in one place, such as a half-finished move
    if not set(years) & {_year(old_year), PLACEHOLDER_YEAR, new_year}:
        return None
    # Change only the years, so the rest of the path stays exactly as it was
    for start, end in reversed(spans):
        location = location[:start] + new_year + location[end:]
    return location


def move_series_folder(source, target):
    """Move the folder and return the path to store, or None to keep the old one"""
    if os.path.lexists(target):
        logger.warn('Not moving %s: %s already exists' % (source, target))
        return None
    # Names that differ only in case collapse into one on macOS and Windows
    parent, name = os.path.split(target)
    try:
        twins = [n for n in os.listdir(parent) if n.casefold() == name.casefold()] if os.path.isdir(parent) else []
    except OSError as e:
        logger.warn('Not moving %s: could not list %s: %s' % (source, parent, e))
        return None
    if twins:
        logger.warn('Not moving %s: %s differs from %s only in case' % (source, os.path.join(parent, twins[0]), target))
        return None
    if not os.path.isdir(source):
        logger.info('Series folder %s does not exist; its path is now %s' % (source, target))
        return target
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.move(source, target)
    except (OSError, shutil.Error) as e:
        logger.warn('Could not move %s to %s: %s' % (source, target, e))
        return None
    logger.info('Moved series folder for the new year: %s --> %s' % (source, target))
    return target
