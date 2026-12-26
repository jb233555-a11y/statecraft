/* eslint-env jest */
import {pagePort, socketPath} from './server';

test.each([
    ['http://localhost:3000', 3000],
    ['http://example.org', 80],
    ['https://example.org', 443],
    ['https://example.org:8443', 8443]
])('uses the page origin for %s', (url, port) => {
    const location = new URL(url);
    expect(pagePort(location)).toBe(port);
    expect(socketPath(location, location.hostname, String(port))).toBe('/ws');
    expect(socketPath(location, location.hostname, 8432)).toBe('');
    expect(socketPath(location, 'other.example.org', port)).toBe('');
});
