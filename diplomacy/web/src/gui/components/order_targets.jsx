import React from 'react';
import PropTypes from 'prop-types';
import {Coordinates, SymbolSizes} from '../maps/standard/SvgStandardMetadata';
import {getUnitCenter, parseLocation} from '../maps/common/common';
import {UTILS} from '../../diplomacy/utils/utils';

export function OrderTargets({tree, type, path}) {
    if (!path.length || !type) return null;
    const next = UTILS.javascript.getTreeValue(tree, [type, ...path]) || [];
    const selected = parseLocation(path[0]);
    const locations = new Set([selected, ...next.map(parseLocation)]);
    return (
        <svg className="order-targets" viewBox="0 0 1835 1360" aria-hidden="true">
            {Array.from(locations).filter(loc => Coordinates[loc]).map(loc => {
                const origin = loc === selected;
                const [x, y] = getUnitCenter(Coordinates, SymbolSizes, loc, origin && type === 'R');
                return <circle key={loc} cx={x} cy={y} r={origin ? 28 : 23}
                               stroke={origin ? '#ffb822' : '#006754'} strokeWidth="7"
                               fill={origin ? 'none' : '#40ebba'} fillOpacity=".35"/>;
            })}
        </svg>
    );
}
OrderTargets.propTypes = {tree: PropTypes.object.isRequired, type: PropTypes.string, path: PropTypes.array.isRequired};
