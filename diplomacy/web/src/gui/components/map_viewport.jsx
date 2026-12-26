import React from 'react';
import PropTypes from 'prop-types';

export function MapViewport({id, children}) {
    const [zoom, setZoom] = React.useState(1);
    const viewport = React.useRef(null);
    const center = React.useRef(null);

    function resize(scale) {
        const box = viewport.current;
        center.current = [(box.scrollLeft + box.clientWidth / 2) / box.scrollWidth,
            (box.scrollTop + box.clientHeight / 2) / box.scrollHeight];
        setZoom(scale);
    }

    React.useLayoutEffect(() => {
        if (!center.current) return;
        const box = viewport.current;
        box.scrollLeft = center.current[0] * box.scrollWidth - box.clientWidth / 2;
        box.scrollTop = center.current[1] * box.scrollHeight - box.clientHeight / 2;
    }, [zoom]);

    return (
        <div className="map-frame">
            <div className="map-controls" role="group" aria-label="Map zoom">
                <span aria-live="polite">{zoom === 1 ? 'Map' : 'Drag to pan'} · {zoom * 100}%</span>
                <button type="button" disabled={zoom === 1} onClick={() => resize(1)}>Fit</button>
                <button type="button" aria-label="Zoom out" disabled={zoom === 1}
                        onClick={() => resize(zoom - 0.5)}>−</button>
                <button type="button" aria-label="Zoom in" disabled={zoom === 4}
                        onClick={() => resize(zoom + 0.5)}>+</button>
            </div>
            <div className="map-scroll" ref={viewport}>
                <div id={id} style={{'--map-width': zoom * 100 + '%'}}>{children}</div>
            </div>
        </div>
    );
}

MapViewport.propTypes = {id: PropTypes.string.isRequired, children: PropTypes.node.isRequired};
