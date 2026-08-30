import React from 'react';
import { Outlet, Link } from 'react-router-dom';
import { BookOpen } from 'lucide-react';

export default function AuthLayout() {
  return (
    <div className="min-h-screen flex">
      {/* Left panel */}
      <div className="hidden lg:flex w-1/2 bg-ink-900 flex-col justify-between p-12">
        <Link to="/" className="flex items-center gap-3">
          <div className="w-9 h-9 bg-white rounded-lg flex items-center justify-center">
            <BookOpen className="w-5 h-5 text-ink-900" />
          </div>
          <div>
            <div className="text-white font-semibold">HDRS</div>
            <div className="text-ink-400 text-xs">Historical Document Restoration</div>
          </div>
        </Link>

        <div>
          <blockquote className="font-serif text-2xl text-white leading-relaxed mb-6 italic">
            "Preserving the voices of the past through the intelligence of the present."
          </blockquote>
          <div className="space-y-3">
            {[
              'Real PyTorch neural network restoration',
              'R-Net, U-Net, and S-Net architectures',
              'CLAHE contrast enhancement + noise reduction',
              'Real PSNR/SSIM quality evaluation',
            ].map((item) => (
              <div key={item} className="flex items-center gap-2 text-ink-300 text-sm">
                <div className="w-1.5 h-1.5 rounded-full bg-parchment-400 shrink-0" />
                {item}
              </div>
            ))}
          </div>
        </div>

        <div className="text-ink-500 text-xs">
          AI Restoration Notice: Restored images are enhanced digital representations.
          Original documents are always preserved separately.
        </div>
      </div>

      {/* Right panel */}
      <div className="flex-1 flex items-center justify-center p-8 bg-parchment-50">
        <div className="w-full max-w-md">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
