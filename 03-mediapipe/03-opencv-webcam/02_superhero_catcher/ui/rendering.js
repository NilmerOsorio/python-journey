// Paint the city once. Each camera update only blits it and draws moving objects.
function paintCity(width, height) {
    const layer = document.createElement('canvas');
    layer.width = width;
    layer.height = height;
    const g = layer.getContext('2d');
    const sky = g.createLinearGradient(0, 0, 0, height);
    sky.addColorStop(0, '#0a173a');
    sky.addColorStop(0.54, '#243662');
    sky.addColorStop(0.83, '#805073');
    sky.addColorStop(1, '#ed9b82');
    g.fillStyle = sky;
    g.fillRect(0, 0, width, height);
    for (let i = 0; i < 60; i++) {
        g.fillStyle = i % 4 ? '#8195bd' : '#c9d7e7';
        const x = (i * 137 + 41) % width, y = (i * 71 + 19) % 290;
        g.fillRect(x, y, 2, 2);
        if (i % 13 === 0) { g.fillRect(x-2, y, 6, 1); g.fillRect(x, y-2, 1, 6); }
    }
    function silhouette(points, colour) {
        g.fillStyle = colour;
        g.beginPath();
        for (const [i, point] of points.entries()) {
            if (i === 0) g.moveTo(...point); else g.lineTo(...point);
        }
        g.closePath(); g.fill();
    }
    // A rooftop beacon projects an original lightning insignia across the dusk sky.
    silhouette([[479,331],[623,67],[682,94],[490,334]], '#c3c0f019');
    g.save();
    g.translate(653, 76);
    g.rotate(-0.38);
    g.fillStyle = '#aab5db';
    g.beginPath(); g.ellipse(0,0,39,29,0,0,2*Math.PI); g.fill();
    silhouette([[5,-22],[-18,4],[-4,4],[-8,20],[18,-7],[4,-7]], '#46557e');
    g.restore();

    // Setbacks, antennae and sparse lit windows give the two skylines distinct silhouettes.
    for (const far of [true, false]) {
        if (!far) {
            // The beacon sits on the crown of a stepped Art Deco tower.
            silhouette([[448,height],[448,355],[459,355],[459,341],[469,341],
                        [469,333],[492,333],[492,341],[503,341],[503,355],
                        [513,355],[513,height]], '#28334d');
            silhouette([[474,331],[484,323],[491,330],[482,336]], '#798099');
            g.fillStyle = '#536079';
            for (let x = 471; x < 493; x += 6) g.fillRect(x,348,2,64);
        }
        const step = far ? 29 : 58;
        for (let i = 0; i * step < width + step; i++) {
            const x = i * step - (far ? 7 : 15);
            const roof = height - (far ? 96 + i * 47 % 89 : 40 + i * 31 % 85);
            const w = step - (far ? 3 : 5);
            g.fillStyle = far ? '#303957' : '#15253f';
            g.fillRect(x,roof,w,height-roof);
            g.fillRect(x+4,roof-7,w-8,9);
            if (i % 3 === 0) {
                g.fillRect(x+w/3,roof-17,w/3,13);
                g.fillRect(x+w/2,roof-28,2,13);
            }
            for (let row=0; roof+10+row*13<height; row++) {
                for (let col=0; 6+col*9<w-4; col++) {
                    if ((i*7 + col*5 + row*3) % 9 < 3) {
                        g.fillStyle = far ? '#555674' : (row % 3 ? '#386077' : '#a88077');
                        g.fillRect(x+5+col*9, roof+8+row*13, far ? 2 : 4, far ? 3 : 5);
                    }
                }
            }
        }
    }
    // A water tower and the rooftop ledge sit behind the yellow net.
    silhouette([[69,355],[86,342],[104,355]], '#101c33');
    g.fillStyle='#101c33'; g.fillRect(72,355,29,23);
    g.fillRect(76,376,3,24); g.fillRect(94,376,3,24);
    g.fillRect(0,height-16,width,16);
    g.fillStyle='#477086'; g.fillRect(0,height-17,width,2);
    return layer;
}

let cityLayer;
function drawScene(canvas, state) {
    const g = canvas.getContext('2d');
    const {width, height, net, netY, netHalf} = state;
    if (!cityLayer || cityLayer.width !== width || cityLayer.height !== height) {
        cityLayer = paintCity(width, height);
    }
    g.drawImage(cityLayer, 0, 0);

    function polygon(points, colour) {
        g.fillStyle = colour;
        g.beginPath();
        points.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y));
        g.closePath();
        g.fill();
    }
    function oval(x, y, rx, ry, colour) {
        g.fillStyle = colour;
        g.beginPath();
        g.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
        g.fill();
    }

    const costumes = [
        ['#ff704e', '#ffd45c', '#814b37'],
        ['#38dbc2', '#b5f8fa', '#b67952'],
        ['#bd82ff', '#ffbade', '#e7ad81']
    ];
    state.heroes.forEach(([x, y, variant]) => {
        g.save();
        g.translate(x, y);
        g.scale(state.radius / 17, state.radius / 17);
        const [suit, accent, skin] = costumes[variant];
        polygon([[-7, -2], [-17, 12], [-5, 9], [0, 16], [10, 10], [17, 11], [7, -2]], suit);
        oval(0, 7, 8, 10, suit);
        oval(0, -5, 11, 11, skin);
        polygon([[-11, -9], [-2, -7], [0, -5], [3, -7], [11, -9], [9, -2], [-9, -2]], '#182849');
        oval(-5, -5, 2.5, 1.4, '#fff');
        oval(5, -5, 2.5, 1.4, '#fff');
        if (variant === 0) {
            polygon([[0, 0], [-4, 7], [0, 7], [-2, 13], [5, 5], [1, 5]], accent);
        } else if (variant === 1) {
            polygon([[0, 1], [5, 7], [0, 13], [-5, 7]], accent);
        } else {
            oval(0, 7, 4, 4, accent);
        }
        g.restore();
    });

    g.save();
    g.translate(net, netY);
    g.beginPath();
    g.moveTo(-netHalf, 0);
    g.quadraticCurveTo(0, 65, netHalf, 0);
    g.closePath();
    g.fillStyle = '#e9ba3930';
    g.fill();
    g.strokeStyle = '#ffd84c';
    g.lineWidth = 3;
    g.stroke();
    g.clip();
    g.lineWidth = 1.8;
    for (let x = -netHalf - 40; x < netHalf + 40; x += 13) {
        for (const direction of [-1, 1]) {
            g.beginPath();
            g.moveTo(x, 0);
            g.lineTo(x + direction * 36, 40);
            g.stroke();
        }
    }
    g.restore();
    g.strokeStyle = '#ffe16c';
    g.lineWidth = 6;
    g.lineCap = 'round';
    g.beginPath();
    g.moveTo(net - netHalf, netY);
    g.lineTo(net + netHalf, netY);
    g.stroke();
}
