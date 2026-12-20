// Read-only After Effects composition audit. Compatible with ExtendScript.
(function () {
    var comp = app.project && app.project.activeItem;
    if (!(comp instanceof CompItem)) {
        alert("Select an active composition.");
        return;
    }
    var output = File.saveDialog("New composition audit report (.tsv)");
    if (!output) return;
    if (!/\.tsv$/i.test(output.name)) output = new File(output.fsName + ".tsv");
    if (output.exists) {
        alert("Choose an unused filename.");
        return;
    }
    var rows = [];
    function field(value) {
        var text = String(value).replace(/[\t\r\n]/g, " ");
        return /^[ ]*[=+@-]/.test(text) ? "'" + text : text;
    }
    function row(group, index, property, value) {
        rows.push([group, index, property, field(value)].join("\t"));
    }
    row("group", "index", "property", "value");
    var keys = ["name", "width", "height", "pixelAspect", "frameRate", "frameDuration",
                "displayStartTime", "duration", "workAreaStart", "workAreaDuration", "numLayers"];
    var i, layer, source, marker;
    for (i = 0; i < keys.length; i++) row("comp", 0, keys[i], comp[keys[i]]);
    row("comp", 0, "workAreaEndExclusive", comp.workAreaStart + comp.workAreaDuration);
    row("comp", 0, "workAreaFrames", Math.round(comp.workAreaDuration / comp.frameDuration));
    if (comp.markerProperty) {
        for (i = 1; i <= comp.markerProperty.numKeys; i++) {
            marker = comp.markerProperty.keyValue(i);
            row("marker", i, "comment", marker.comment);
            row("marker", i, "timeSeconds", comp.markerProperty.keyTime(i));
            row("marker", i, "durationSeconds", marker.duration);
        }
    }
    for (i = 1; i <= comp.numLayers; i++) {
        layer = comp.layer(i);
        row("layer", i, "name", layer.name);
        row("layer", i, "enabled", layer.enabled);
        row("layer", i, "inPoint", layer.inPoint);
        row("layer", i, "outPoint", layer.outPoint);
        row("layer", i, "stretch", layer.stretch);
        if (layer instanceof AVLayer) {
            source = layer.source;
            if (source instanceof FootageItem) row("layer", i, "missingFootage", source.footageMissing);
            row("layer", i, "timeRemap", layer.timeRemapEnabled);
            if ((source instanceof FootageItem || source instanceof CompItem) && source.frameRate > 0 &&
                    !(source.mainSource && source.mainSource.isStill)) {
                row("layer", i, "sourceFrameRate", source.frameRate);
                if (Math.abs(source.frameRate - comp.frameRate) > 0.001) {
                    row("layer", i, "frameRateMismatch", source.frameRate + " vs " + comp.frameRate);
                }
            }
        }
    }
    output.encoding = "UTF-8";
    if (!output.open("w")) throw new Error(output.error);
    try {
        if (!output.write(rows.join("\n") + "\n")) throw new Error(output.error);
    } finally {
        output.close();
    }
}());
