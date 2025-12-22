import React, { useState } from 'react';
import { Upload, AlertCircle, CheckCircle, FileAudio, FileVideo, FileImage, ShieldAlert } from 'lucide-react';

const API_BASE = 'http://127.0.0.1:8000';

function App() {
    const [file, setFile] = useState(null);
    const [analyzing, setAnalyzing] = useState(false);
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);

    const handleFileChange = (e) => {
        if (e.target.files && e.target.files[0]) {
            setFile(e.target.files[0]);
            setResult(null);
            setError(null);
        }
    };

    const analyze = async () => {
        if (!file) return;
        setAnalyzing(true);
        setError(null);

        const formData = new FormData();
        formData.append('file', file);

        let endpoint = '/analyze/image';
        if (file.type.startsWith('audio')) endpoint = '/analyze/audio';
        if (file.type.startsWith('video')) endpoint = '/analyze/video';

        try {
            const res = await fetch(`${API_BASE}${endpoint}`, {
                method: 'POST',
                body: formData,
            });
            if (!res.ok) throw new Error('Analysis failed');
            const data = await res.json();
            setResult(data);
        } catch (err) {
            setError(err.message);
        } finally {
            setAnalyzing(false);
        }
    };

    const getRiskColor = (band) => {
        if (band === 'red') return 'text-veridex-red';
        if (band === 'amber') return 'text-veridex-amber';
        return 'text-veridex-green';
    };

    const getRiskBg = (band) => {
        if (band === 'red') return 'bg-red-50 border-veridex-red';
        if (band === 'amber') return 'bg-yellow-50 border-veridex-amber';
        return 'bg-green-50 border-veridex-green';
    };

    return (
        <div className="min-h-screen p-8 max-w-5xl mx-auto">
            {/* Header */}
            <header className="flex items-center gap-4 mb-12">
                <div className="w-10 h-10 bg-veridex-black text-white flex items-center justify-center font-bold rounded">V</div>
                <h1 className="text-2xl font-bold tracking-tight">Veridex <span className="text-veridex-gray font-normal text-lg">Forensic Engine</span></h1>
            </header>

            <main className="grid md:grid-cols-2 gap-12">
                {/* Upload Zone */}
                <section className="space-y-6">
                    <div className="card border-2 border-dashed border-gray-300 hover:border-veridex-black transition-colors cursor-pointer relative h-64 flex flex-col items-center justify-center text-center p-8">
                        <input
                            type="file"
                            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                            onChange={handleFileChange}
                            accept="image/*,audio/*,video/*"
                        />
                        <Upload className="w-12 h-12 text-veridex-gray mb-4" />
                        <h3 className="font-medium text-lg">Drop media to analyze</h3>
                        <p className="text-veridex-gray text-sm mt-2">Supports JPG, PNG, MP3, WAV, MP4</p>
                        {file && (
                            <div className="mt-4 bg-gray-100 px-4 py-2 rounded flex items-center gap-2">
                                <FileImage className="w-4 h-4" />
                                <span className="text-sm font-mono truncate max-w-[200px]">{file.name}</span>
                            </div>
                        )}
                    </div>

                    <button
                        onClick={analyze}
                        disabled={!file || analyzing}
                        className="btn-primary w-full flex items-center justify-center gap-2"
                    >
                        {analyzing ? 'Analyzing Artifacts...' : 'Run Forensic Analysis'}
                    </button>

                    {error && (
                        <div className="p-4 bg-red-100 text-red-800 rounded-lg text-sm">
                            {error}
                        </div>
                    )}
                </section>

                {/* Results Zone */}
                <section>
                    {!result ? (
                        <div className="h-full flex items-center justify-center text-veridex-gray/50 border-2 border-dashed border-gray-100 rounded-xl">
                            <div className="text-center">
                                <ShieldAlert className="w-16 h-16 mx-auto mb-4 opacity-20" />
                                <p>Results will appear here</p>
                            </div>
                        </div>
                    ) : (
                        <div className={`card border-l-4 ${getRiskBg(result.risk_band)} animate-in fade-in slide-in-from-bottom-4 duration-500`}>
                            <div className="flex justify-between items-start mb-6">
                                <div>
                                    <h2 className="text-sm font-bold text-veridex-gray uppercase tracking-wider mb-1">Authenticity Score</h2>
                                    <div className={`text-6xl font-black ${getRiskColor(result.risk_band)}`}>
                                        {result.score}<span className="text-2xl text-gray-400 font-medium">/10</span>
                                    </div>
                                </div>
                                <div className={`risk-badge ${result.risk_band === 'red' ? 'risk-red' : result.risk_band === 'amber' ? 'risk-amber' : 'risk-green'}`}>
                                    {result.risk_band.toUpperCase()} RISK
                                </div>
                            </div>

                            <div className="space-y-4">
                                <div>
                                    <h3 className="text-sm font-semibold mb-1">Forensic Explanation</h3>
                                    <p className="text-veridex-gray leading-relaxed">{result.explanation}</p>
                                </div>

                                <div className="pt-4 border-t border-gray-100 flex justify-between text-xs text-gray-400 font-mono">
                                    <span>ID: {result.id.slice(0, 8)}</span>
                                    <span>{new Date(result.timestamp * 1000).toLocaleString()}</span>
                                </div>
                            </div>
                        </div>
                    )}
                </section>
            </main>

            {/* Dashboard Mini-Link */}
            <footer className="mt-20 text-center text-veridex-gray text-sm">
                <p>Veridex MVP v1.0.0 &copy; 2025</p>
            </footer>
        </div>
    );
}

export default App;
