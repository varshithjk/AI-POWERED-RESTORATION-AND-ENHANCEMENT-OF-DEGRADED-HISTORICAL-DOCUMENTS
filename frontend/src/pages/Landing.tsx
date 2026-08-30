import React from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, ArrowRight, Cpu, Brain, FlaskConical, Shield, ChevronRight, Info } from 'lucide-react';

export default function Landing() {
  return (
    <div className="min-h-screen bg-parchment-50 font-sans">
      {/* Nav */}
      <nav className="fixed top-0 inset-x-0 z-50 bg-white/90 backdrop-blur-sm border-b border-parchment-200">
        <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-ink-800 rounded-lg flex items-center justify-center">
              <BookOpen className="w-4 h-4 text-white" />
            </div>
            <span className="font-semibold text-ink-900 text-sm">Historical Document Restoration System</span>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/login" className="btn-secondary text-xs py-2">Sign In</Link>
            <Link to="/register" className="btn-primary text-xs py-2">Get Started</Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-32 pb-20 px-6">
        <div className="max-w-4xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-parchment-100 text-parchment-700 text-xs font-medium mb-8 border border-parchment-200">
            <div className="w-1.5 h-1.5 rounded-full bg-green-500" />
            Powered by PyTorch · R-Net · U-Net · S-Net
          </div>

          <h1 className="font-serif text-5xl md:text-6xl text-ink-900 leading-tight mb-6">
            Restore Historical Documents{' '}
            <span className="text-parchment-600 italic">with AI</span>
          </h1>

          <p className="text-lg text-ink-500 leading-relaxed max-w-2xl mx-auto mb-10">
            Enhance faded, noisy, and degraded historical documents while preserving
            recoverable textual and structural information. Real neural network inference.
            Real results.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link to="/register" className="btn-primary text-base px-8 py-3">
              Start Restoration
              <ArrowRight className="w-4 h-4" />
            </Link>
            <a href="#how-it-works" className="btn-secondary text-base px-8 py-3">
              How It Works
            </a>
          </div>
        </div>
      </section>

      {/* Scientific Notice */}
      <section className="px-6 pb-16">
        <div className="max-w-3xl mx-auto">
          <div className="notice-box rounded-xl">
            <Info className="w-5 h-5 shrink-0 text-amber-600 mt-0.5" />
            <div>
              <strong className="font-semibold">AI Restoration Notice</strong>
              <p className="mt-1 text-sm">
                The restored image is an enhanced digital representation. The original document is
                preserved separately. AI restoration may alter damaged visual regions and should not
                replace the archival original. The system distinguishes between clearly visible text
                (enhanced), faint text (restored where recoverable), and missing text (not fabricated).
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Models */}
      <section id="how-it-works" className="px-6 py-16 bg-white border-y border-parchment-200">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="font-serif text-3xl text-ink-900 mb-3">AI Architecture</h2>
            <p className="text-ink-500">Three specialized neural networks for comprehensive document restoration</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[
              {
                name: 'R-Net',
                subtitle: 'Residual CNN',
                icon: Brain,
                color: 'bg-blue-50 border-blue-200',
                iconBg: 'bg-blue-100 text-blue-700',
                description: 'Deep residual network with dilated convolutions for faded text recovery and character stroke restoration.',
                features: ['Residual blocks', 'Dilated convolutions', 'Character edge enhancement'],
              },
              {
                name: 'U-Net',
                subtitle: 'Encoder-Decoder',
                icon: Cpu,
                color: 'bg-emerald-50 border-emerald-200',
                iconBg: 'bg-emerald-100 text-emerald-700',
                description: 'Encoder-decoder architecture with skip connections for document binarization and structural restoration.',
                features: ['Skip connections', 'Multi-scale features', 'Pixel-level restoration'],
              },
              {
                name: 'S-Net',
                subtitle: 'Refinement Network',
                icon: FlaskConical,
                color: 'bg-violet-50 border-violet-200',
                iconBg: 'bg-violet-100 text-violet-700',
                description: 'Multi-scale refinement with channel attention for stroke sharpening and artifact suppression.',
                features: ['Channel attention', 'Residual correction', 'Edge refinement'],
              },
            ].map((model) => (
              <div key={model.name} className={`card border ${model.color} p-6`}>
                <div className={`w-10 h-10 rounded-xl ${model.iconBg} flex items-center justify-center mb-4`}>
                  <model.icon className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-ink-900 text-lg">{model.name}</h3>
                <p className="text-xs text-ink-400 font-medium mb-3">{model.subtitle}</p>
                <p className="text-sm text-ink-600 leading-relaxed mb-4">{model.description}</p>
                <ul className="space-y-1">
                  {model.features.map((f) => (
                    <li key={f} className="flex items-center gap-2 text-xs text-ink-500">
                      <ChevronRight className="w-3 h-3" />
                      {f}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pipeline */}
      <section className="px-6 py-16">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-10">
            <h2 className="font-serif text-3xl text-ink-900 mb-3">Processing Pipeline</h2>
            <p className="text-ink-500">Every step produces real outputs — no fake data</p>
          </div>

          <div className="flex flex-wrap justify-center gap-3">
            {[
              'Upload', 'Validate', 'Grayscale', 'Noise Reduction',
              'Background Correction', 'CLAHE Enhancement', 'Normalize',
              'PyTorch Inference', 'Tile Blending', 'Evaluate', 'Store', 'Download'
            ].map((step, i) => (
              <React.Fragment key={step}>
                <span className="inline-flex items-center px-3 py-1.5 rounded-lg bg-white border border-parchment-200 text-xs font-medium text-ink-700 shadow-sm">
                  {step}
                </span>
                {i < 11 && <span className="text-ink-300 self-center text-lg">→</span>}
              </React.Fragment>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 py-16 bg-ink-900">
        <div className="max-w-2xl mx-auto text-center">
          <h2 className="font-serif text-3xl text-white mb-4">
            Begin Your Research
          </h2>
          <p className="text-ink-300 mb-8">
            Upload a historical document and experience real AI-powered restoration with Kannada, English, and other archival materials.
          </p>
          <Link to="/register" className="inline-flex items-center gap-2 px-8 py-3 rounded-lg bg-parchment-300 text-ink-900 font-medium hover:bg-parchment-200 transition-colors">
            Create Account
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="px-6 py-8 border-t border-parchment-200 bg-white">
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-ink-400">
          <span>AI-Powered Historical Document Restoration System</span>
          <span>R-Net · U-Net · S-Net · PyTorch · MongoDB · FastAPI</span>
        </div>
      </footer>
    </div>
  );
}
