"""Publish an approved APK and stable manifest; local operator CLI only."""
import argparse
import json
from pathlib import Path

from client_updates import MAX_VERSION, ReleaseError, publish_release, validate_record


MAX_REPLY_BYTES = 60000


def checked_response_budget(metadata):
    """Conservative Flask JSON body bound, before publishing any artifact.

    The deployed client caps update replies at 65,536 bytes. Flask's default
    ensure_ascii=True expands Chinese/emoji/control characters. Include the
    longest valid current-version integer, false flags (longer than true),
    normal json.dumps whitespace and the provider's trailing newline.
    """
    record = validate_record(metadata)
    latest = {key: value for key, value in record.items() if key not in ('file', 'artifact')}
    latest['apk_url'] = '/downloads/client/' + record['artifact'] + '.apk'
    body = dict(schema=1, platform='android', channel='stable',
        current_version_code=MAX_VERSION, update_available=False,
        required_update=False, latest=latest)
    size = len((json.dumps(body, ensure_ascii=True, allow_nan=False)+'\n').encode('ascii'))
    if size > MAX_REPLY_BYTES:
        raise ReleaseError('Update response would exceed the 60000-byte publication budget; shorten release notes')
    return dict(max_encoded_response_bytes=size, publication_limit=MAX_REPLY_BYTES,
                client_response_limit=65536)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1]/'published')
    parser.add_argument('--apk', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True,
                        help='JSON release record, not an existing full catalogue')
    parser.add_argument('--hardlink', action='store_true',
                        help='Use a same-volume NTFS hardlink; approved source must remain immutable')
    args = parser.parse_args()
    metadata = json.loads(args.metadata.read_text(encoding='utf-8-sig'))
    budget = checked_response_budget(metadata)
    result = publish_release(args.root, args.apk, metadata, hardlink=args.hardlink)
    print(json.dumps(dict(published=True, latest=result['latest'],
        catalogue=str(args.root.resolve()/'stable.json'), response_budget=budget), ensure_ascii=False))


if __name__ == '__main__':
    main()
