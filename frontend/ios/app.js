import React, { useState, useEffect, useRef } from 'react';
import ReactDOM from 'react-dom/client';
import { Camera, Zap, Image as ImageIcon, ShieldCheck } from 'lucide-react';
import { analyzeImageLocal } from './forensics.js';

const e = React.createElement;

function Gauge({ score, risk }) {
    const radius = 100;
    const circumference = 2 * Math.PI * radius;
    const offset = circumference - (score / 10) * circumference;

    const getColor = (risk) => {
        if (risk === 'red') return '#ff4d6d';
        if (risk === 'amber') return '#ffb703';
        if (risk === 'green') return '#06d6a0';
        return '#4cc9f0';
    };

    return e('div', { className: 'gauge-wrap' }, [
        e('svg', {
            className: 'gauge-svg',
            viewBox: '0 0 240 240', // Fix scaling alignment
            width: 240,
            height: 240,
            key: 'svg'
        }, [
            e('circle', { className: 'gauge-bg', cx: 120, cy: 120, r: radius, key: 'bg' }),
            e('circle', {
                className: 'gauge-progress',
                cx: 120, cy: 120, r: radius,
                key: 'progress',
                style: {
                    strokeDasharray: circumference,
                    strokeDashoffset: isNaN(offset) ? circumference : offset,
                    stroke: getColor(risk)
                }
            })
        ]),
        e('div', { className: 'gauge-content', key: 'content' }, [
            e('span', { className: 'score-label', key: 'label' }, 'Authenticity'),
            e('span', { className: 'score-value', key: 'value' }, score || 0),
            e('div', {
                className: 'status-badge',
                key: 'badge',
                style: { color: getColor(risk), borderColor: getColor(risk) }
            }, risk ? risk.toUpperCase() + ' RISK' : 'READY')
        ])
    ]);
}

function App() {
    const [analyzing, setAnalyzing] = useState(false);
    const [result, setResult] = useState({ score: 0, risk_band: null, explanation: "Upload an image to start 100% offline forensic analysis." });
    const [preview, setPreview] = useState(null);
    const imgRef = useRef(null);

    const handleFile = (e_event) => {
        const file = e_event.target.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (event) => {
            setPreview(event.target.result);
            // Reset result but keep preview
            setResult({ score: 0, risk_band: null, explanation: "Image loaded. Ready for scan." });
        };
        reader.readAsDataURL(file);
    };

    const resetApp = () => {
        setPreview(null);
        setResult({ score: 0, risk_band: null, explanation: "Upload an image to start 100% offline forensic analysis." });
        setAnalyzing(false);
    };

    const runAnalysis = async () => {
        if (!imgRef.current || !preview) return;

        setAnalyzing(true);
        setResult({ ...result, explanation: "Running local forensics..." });

        try {
            // Give time for UI to update before heavy WASM work
            await new Promise(r => setTimeout(r, 100));

            const localResult = await analyzeImageLocal(imgRef.current);
            setResult(localResult);
        } catch (err) {
            setResult({ ...result, explanation: "Engine Error: " + err.message });
            console.error(err);
        } finally {
            setAnalyzing(false);
        }
    };

    const isAnalyzed = result.risk_band !== null;

    return e('div', { className: 'app-container' }, [
        e('header', { key: 'header' }, [
            e('div', { className: 'logo' }, [
                e('div', { className: 'logo-v' }, 'V'),
                e('span', { className: 'logo-text' }, 'Veridex')
            ]),
            e(ShieldCheck, { size: 24, className: 'text-dim' })
        ]),

        e('main', { className: 'main-content', key: 'main' }, [
            // Side 1: Image Preview
            e('div', { className: 'preview-container', key: 'preview' }, [
                preview ?
                    e('img', {
                        src: preview,
                        className: 'preview-img',
                        ref: imgRef,
                        alt: 'Target'
                    }) :
                    e(ImageIcon, { size: 64, className: 'placeholder-icon' })
            ]),

            // Side 2: Gauge
            e('div', { className: 'gauge-container', key: 'gauge-cont' }, [
                analyzing && e('div', { className: 'scanning-glow', key: 'glow' }),
                e(Gauge, { score: result.score, risk: result.risk_band, key: 'gauge' })
            ])
        ]),

        e('div', { className: 'controls', key: 'controls' }, [
            e('div', { className: 'explanation-card' }, result.explanation),

            // Condition 1: Showing Result? (Scan New Image)
            isAnalyzed ?
                e('button', {
                    className: 'scan-btn',
                    onClick: resetApp,
                    style: { background: 'rgba(255, 255, 255, 0.1)' }
                }, [
                    e(Camera, { size: 24, key: 'icon' }),
                    e('span', { key: 'text' }, 'Scan New Image')
                ]) :
                // Condition 2: Preview Loaded? (Run Scan)
                preview && !analyzing ?
                    e('div', { style: { display: 'flex', gap: '10px' } }, [
                        e('button', {
                            className: 'scan-btn',
                            onClick: resetApp,
                            style: { flex: 1, background: 'rgba(255,255,255,0.05)', fontSize: '0.9rem' }
                        }, 'Back'),
                        e('button', {
                            className: 'scan-btn',
                            onClick: runAnalysis,
                            style: { flex: 2, background: 'linear-gradient(45deg, #4cc9f0, #7209b7)', border: 'none' }
                        }, [
                            e(Zap, { size: 24, key: 'icon' }),
                            e('span', { key: 'text' }, 'Run Deep Scan')
                        ])
                    ]) :
                    // Condition 3: Default (Select Image)
                    e('label', { className: 'scan-btn' }, [
                        e('input', { type: 'file', hidden: true, onChange: handleFile, accept: 'image/*', key: 'input' }),
                        e(Camera, { size: 24, key: 'icon' }),
                        e('span', { key: 'text' }, analyzing ? 'Analyzing...' : 'Select Image')
                    ])
        ])
    ]);
}

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(e(App));
