// Create the map
const map = new maplibregl.Map({
    container: 'map',

    style: {
        version: 8,
        sources: {},
        layers: [
            {
                id: 'background',
                type: 'background',
                paint: {
                    'background-color': '#B7CED5'
                }
            }
        ]
    },

    center: [0, 20],
    zoom: 1.5,
    minZoom: 1
});

// Add zoom and rotation controls
map.addControl(new maplibregl.NavigationControl());

// Load country data
map.on('load', function () {

    map.addSource('countries', {
        type: 'geojson',
        data: 'data/countries_with_energy.geojson'
    });

    // Country fill
    map.addLayer({
        id: 'country-fill',
        type: 'fill',
        source: 'countries',
        paint: {
            'fill-color': [
                'case',

                // Countries with no data
                ['==', ['get', 'fossil_share_electricity_pct'], null],
                '#708B9B',

                // Countries with data
                [
                    'interpolate',
                    ['linear'],
                    ['get', 'fossil_share_electricity_pct'],
                    0, '#19452F',
                    20, '#356B49',
                    40, '#6F9D70',
                    60, '#A9C5A0',
                    80, '#DCE5D5',
                    100, '#F1F3E8'
                ]
            ]
        }
    });

    // Country borders
    map.addLayer({
        id: 'country-borders',
        type: 'line',
        source: 'countries',
        paint: {
            'line-color': '#A4B4A5',
            'line-width': 0.8
        }
    });

    // Highlight selected country
    map.addLayer({
        id: 'country-highlight',
        type: 'line',
        source: 'countries',
        paint: {
            'line-color': '#FFD166',
            'line-width': 3
        },
        filter: ['==', ['get', 'name'], '']
    });

    // Make countries clickable
    map.on('click', 'country-fill', function (e) {

        const properties = e.features[0].properties;

        const name = properties.name;
        const fossilShare = properties.fossil_share_electricity_pct;
        const year = properties.fossil_share_electricity_year;

        // Highlight the selected country
        map.setFilter('country-highlight', [
            '==',
            ['get', 'name'],
            name
        ]);

        // Update information panel
        const panel = document.getElementById('country-panel');

        if (!panel) {
            console.error('Country information panel not found!');
            return;
        }

        panel.innerHTML = `
            <h2>${name}</h2>

            <h3>Electricity Statistics</h3>

            <p>
                <strong>Fossil-fuel electricity:</strong>
                ${fossilShare !== null && fossilShare !== undefined
                    ? Number(fossilShare).toFixed(1) + '%'
                    : 'No data available'}
            </p>

            <p>
                <strong>Data year:</strong>
                ${year ?? 'Unavailable'}
            </p>
        `;
    });

    // Change cursor when hovering over a country
    map.on('mouseenter', 'country-fill', function () {
        map.getCanvas().style.cursor = 'pointer';
    });

    map.on('mouseleave', 'country-fill', function () {
        map.getCanvas().style.cursor = '';
    });

});