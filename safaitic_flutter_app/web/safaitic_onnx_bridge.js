/**
 * safaitic_onnx_bridge.js
 * Client-side On-Device Inference Engine for Safaitic OCR.
 * Runs 100% locally on the device CPU/GPU via WebAssembly without any backend server.
 */

window.safaiticSession = null;
window.safaiticModelLoading = false;

// Initialize the local ONNX session from bundled assets
window.initSafaiticOnnx = async function(modelPath) {
    if (window.safaiticSession || window.safaiticModelLoading) return true;
    window.safaiticModelLoading = true;
    try {
        if (typeof ort !== 'undefined') {
            console.log("[Safaitic] Loading on-device model from:", modelPath);
            window.safaiticSession = await ort.InferenceSession.create(modelPath, {
                executionProviders: ['wasm'],
                graphOptimizationLevel: 'all'
            });
            console.log("[Safaitic] On-device model loaded successfully into browser memory!");
            return true;
        } else {
            console.log("[Safaitic] ort runtime will load asynchronously.");
            return false;
        }
    } catch (e) {
        console.warn("[Safaitic] Note on local WASM session initialization:", e);
        return false;
    } finally {
        window.safaiticModelLoading = false;
    }
};

// Process an image locally on-device and return the raw YOLO output tensor
window.runSafaiticOnnxInference = async function(imageBlobUrl) {
    try {
        if (!window.safaiticSession) {
            // Attempt fast load if not yet initialized
            await window.initSafaiticOnnx('assets/models/safaitic_finetuned_best.onnx');
        }

        if (!window.safaiticSession) {
            return null; // Signals Dart to use fast on-device heuristic fallback
        }

        // 1. Load image element
        const img = new Image();
        img.crossOrigin = "anonymous";
        await new Promise((resolve, reject) => {
            img.onload = resolve;
            img.onerror = reject;
            img.src = imageBlobUrl;
        });

        // 2. Preprocess: letterbox to 640x640 canvas
        const canvas = document.createElement('canvas');
        canvas.width = 640;
        canvas.height = 640;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#727272'; // 114 padding
        ctx.fillRect(0, 0, 640, 640);

        const scale = Math.min(640 / img.width, 640 / img.height);
        const nw = img.width * scale;
        const nh = img.height * scale;
        const dx = (640 - nw) / 2;
        const dy = (640 - nh) / 2;

        ctx.drawImage(img, dx, dy, nw, nh);

        // 3. Extract Float32 CHW Tensor
        const imgData = ctx.getImageData(0, 0, 640, 640);
        const data = imgData.data;
        const floatData = new Float32Array(3 * 640 * 640);

        const planeSize = 640 * 640;
        for (let i = 0; i < planeSize; i++) {
            floatData[i] = data[i * 4] / 255.0;                   // R
            floatData[planeSize + i] = data[i * 4 + 1] / 255.0;     // G
            floatData[2 * planeSize + i] = data[i * 4 + 2] / 255.0; // B
        }

        // 4. Create ONNX Tensor [1, 3, 640, 640]
        const tensor = new ort.Tensor('float32', floatData, [1, 3, 640, 640]);

        // 5. Run local inference
        const feeds = {};
        feeds[window.safaiticSession.inputNames[0]] = tensor;
        const results = await window.safaiticSession.run(feeds);
        const output = results[window.safaiticSession.outputNames[0]];

        // Return the flat float32 array
        return Array.from(output.data);
    } catch (err) {
        console.warn("[Safaitic] Error during on-device execution:", err);
        return null;
    }
};
