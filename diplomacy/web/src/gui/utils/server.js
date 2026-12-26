export function pagePort(location) {
    return Number(location.port || (location.protocol === 'https:' ? 443 : 80));
}

export function socketPath(location, hostname, port) {
    return hostname === location.hostname && Number(port) === pagePort(location) ? '/ws' : '';
}
