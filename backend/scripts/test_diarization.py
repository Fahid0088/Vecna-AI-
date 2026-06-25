#!/usr/bin/env python3
"""
FOCUSED DIARIZATION TEST - Tests speaker identification directly
without requiring full pipeline dependencies.
"""

import os
import sys
import json
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Any
from scipy.io import wavfile

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.diarization.pyannote_diarizer import load_pyannote, diarize


class RTTMParser:
    """Parse RTTM reference labels."""

    @staticmethod
    def parse(rttm_path: str) -> List[Dict[str, Any]]:
        segments = []
        with open(rttm_path, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 8:
                    start_time = float(parts[3])
                    duration = float(parts[4])
                    speaker_id = parts[7]
                    end_time = start_time + duration
                    
                    segments.append({
                        'speaker': speaker_id,
                        'start': start_time,
                        'end': end_time,
                        'duration': duration
                    })
        
        segments.sort(key=lambda x: x['start'])
        return segments


class DiarizationTester:
    """Test diarization against ground truth."""

    def __init__(self):
        self.test_audio_dir = Path(__file__).parent.parent / "test_assets" / "ami"
        self.results_dir = Path(__file__).parent.parent / "test_results"
        self.results_dir.mkdir(exist_ok=True)
        
        self.test_audio = self.test_audio_dir / "ES2004a.Mix-Headset.wav"
        self.test_rttm = self.test_audio_dir / "ES2004a.rttm"

    def load_audio(self) -> Tuple[np.ndarray, int]:
        """Load WAV file."""
        sr, audio = wavfile.read(str(self.test_audio))
        # Normalize to float32 [-1, 1]
        if audio.dtype == np.int16:
            audio = audio.astype(np.float32) / 32768.0
        elif audio.dtype != np.float32:
            audio = audio.astype(np.float32)
        return audio, sr

    def compute_accuracy(self, predicted: List[Dict], ground_truth: List[Dict]) -> Dict[str, Any]:
        """Compute speaker accuracy at 100ms intervals."""
        
        metrics = {
            'total_ref_segments': len(ground_truth),
            'total_pred_segments': len(predicted),
            'ref_speakers': sorted(set(s['speaker'] for s in ground_truth)),
            'pred_speakers': sorted(set(s['speaker'] for s in predicted)),
            'confusion_matrix': {},
            'accuracy': 0.0,
            'errors': []
        }
        
        if not ground_truth or not predicted:
            metrics['errors'].append('Empty segments')
            return metrics
        
        # Find max duration
        max_duration = max(
            max(s['end'] for s in ground_truth),
            max(s['end'] for s in predicted)
        )
        
        correct_frames = 0
        total_frames = 0
        
        # Check at 100ms intervals
        for t in np.arange(0, max_duration, 0.1):
            # Find reference speaker
            ref_speaker = None
            for seg in ground_truth:
                if seg['start'] <= t < seg['end']:
                    ref_speaker = seg['speaker']
                    break
            
            # Find predicted speaker
            pred_speaker = None
            for seg in predicted:
                if seg['start'] <= t < seg['end']:
                    pred_speaker = seg['speaker']
                    break
            
            if ref_speaker is not None:
                total_frames += 1
                if ref_speaker == pred_speaker:
                    correct_frames += 1
                else:
                    key = f"{ref_speaker} -> {pred_speaker or 'SILENCE'}"
                    metrics['confusion_matrix'][key] = metrics['confusion_matrix'].get(key, 0) + 1
        
        if total_frames > 0:
            metrics['accuracy'] = correct_frames / total_frames
        
        return metrics

    def run_test(self) -> Dict[str, Any]:
        """Run diarization test."""
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'test_file': str(self.test_audio),
            'ground_truth': str(self.test_rttm),
        }

        print("\n" + "="*80)
        print("DIARIZATION TEST: Speaker Identification Accuracy")
        print("="*80)

        # Check files exist
        if not self.test_audio.exists():
            print(f"❌ Test audio not found: {self.test_audio}")
            return report
        if not self.test_rttm.exists():
            print(f"❌ RTTM reference not found: {self.test_rttm}")
            return report
        
        print(f"✅ Test audio: {self.test_audio}")
        print(f"✅ Reference labels: {self.test_rttm}")

        # Load audio
        print("\n" + "-"*80)
        print("Loading test audio...")
        print("-"*80)
        try:
            audio, sr = self.load_audio()
            duration = len(audio) / sr
            print(f"✅ Audio: {sr} Hz, {duration:.2f}s, {len(audio)} samples")
            report['audio'] = {'sr': sr, 'duration': duration, 'samples': len(audio)}
        except Exception as e:
            print(f"❌ Failed to load audio: {e}")
            report['error'] = str(e)
            return report

        # Load ground truth
        print("\n" + "-"*80)
        print("Loading ground truth labels (RTTM)...")
        print("-"*80)
        try:
            gt_segments = RTTMParser.parse(str(self.test_rttm))
            gt_speakers = sorted(set(s['speaker'] for s in gt_segments))
            print(f"✅ RTTM: {len(gt_segments)} segments, {len(gt_speakers)} speakers")
            print(f"   Speakers: {gt_speakers}")
            
            print("\n   First 10 reference segments:")
            for i, seg in enumerate(gt_segments[:10]):
                print(f"   {i+1:2d}. {seg['speaker']:10s} {seg['start']:7.2f}s - {seg['end']:7.2f}s ({seg['duration']:5.2f}s)")
            
            report['ground_truth'] = {
                'segment_count': len(gt_segments),
                'speaker_count': len(gt_speakers),
                'speakers': gt_speakers
            }
        except Exception as e:
            print(f"❌ Failed to load RTTM: {e}")
            report['error'] = str(e)
            return report

        # Test diarization
        print("\n" + "-"*80)
        print("Testing diarization...")
        print("-"*80)
        
        # Check for HF_TOKEN
        hf_token = os.getenv('HF_TOKEN', '')
        if hf_token:
            print(f"ℹ️  HF_TOKEN set: Using real pyannote/speaker-diarization-3.1")
        else:
            print(f"⚠️  HF_TOKEN not set: Using fallback heuristic (energy-based, NOT speaker-aware)")
        
        try:
            # Load pyannote if token available
            pipeline = None
            if hf_token:
                print("  Loading pyannote pipeline...")
                pipeline = load_pyannote(hf_token)
                if pipeline:
                    print("  ✅ Pyannote loaded successfully")
                else:
                    print("  ❌ Pyannote load failed, will use fallback")
            
            # Run diarization
            print("  Running diarization...")
            pred_segments = diarize(pipeline, audio, sr)
            
            pred_speakers = sorted(set(s['speaker'] for s in pred_segments))
            print(f"✅ Diarization complete: {len(pred_segments)} segments, {len(pred_speakers)} speakers")
            print(f"   Speakers: {pred_speakers}")
            
            print("\n   First 10 predicted segments:")
            for i, seg in enumerate(pred_segments[:10]):
                print(f"   {i+1:2d}. {seg['speaker']:10s} {seg['start']:7.2f}s - {seg['end']:7.2f}s")
            
            report['prediction'] = {
                'segment_count': len(pred_segments),
                'speaker_count': len(pred_speakers),
                'speakers': pred_speakers,
                'using_fallback': pipeline is None
            }
            
        except Exception as e:
            print(f"❌ Diarization failed: {e}")
            import traceback
            traceback.print_exc()
            report['error'] = str(e)
            return report

        # Compute accuracy
        print("\n" + "-"*80)
        print("Computing accuracy metrics...")
        print("-"*80)
        
        metrics = self.compute_accuracy(pred_segments, gt_segments)
        
        print(f"✅ Accuracy: {metrics['accuracy']*100:.1f}%")
        print(f"   Reference speakers: {metrics['ref_speakers']}")
        print(f"   Predicted speakers: {metrics['pred_speakers']}")
        print(f"   Correct frames: {int(metrics['accuracy'] * sum(1 for _ in np.arange(0, 100, 0.1)))}/{int(sum(1 for _ in np.arange(0, 100, 0.1)))}")
        
        if metrics['confusion_matrix']:
            print(f"\n   🔴 Speaker confusion (top 10):")
            confusion_sorted = sorted(metrics['confusion_matrix'].items(), key=lambda x: x[1], reverse=True)
            for confusion, count in confusion_sorted[:10]:
                print(f"      {confusion}: {count} frames")
        
        report['metrics'] = metrics

        # Diagnosis
        print("\n" + "="*80)
        print("DIAGNOSIS")
        print("="*80)
        
        if metrics['accuracy'] > 0.7:
            print("✅ DIARIZATION WORKING WELL")
            print(f"   Speaker accuracy: {metrics['accuracy']*100:.1f}%")
            print(f"   This is acceptable for most use cases")
        elif metrics['accuracy'] > 0.3:
            print("⚠️  DIARIZATION PARTIALLY WORKING")
            print(f"   Speaker accuracy: {metrics['accuracy']*100:.1f}%")
            print(f"   Performance is degraded but usable")
        else:
            print("❌ DIARIZATION BROKEN")
            print(f"   Speaker accuracy: {metrics['accuracy']*100:.1f}%")
            
            # Root cause analysis
            print(f"\n   ROOT CAUSE ANALYSIS:")
            if report['prediction']['using_fallback']:
                print(f"   • Currently using FALLBACK heuristic (energy-based segmentation)")
                print(f"   • Fallback has NO speaker identification capability")
                print(f"   • It only detects silence/energy drops and assigns labels randomly")
                print(f"\n   SOLUTION:")
                print(f"   1. Set HF_TOKEN environment variable:")
                print(f"      • Get token from https://huggingface.co/settings/tokens")
                print(f"      • Run: $env:HF_TOKEN='hf_your_token_here'")
                print(f"   2. This enables real pyannote/speaker-diarization-3.1 model")
                print(f"   3. Re-run test to verify improvement")
            else:
                print(f"   • Pyannote is loaded but accuracy is still very low")
                print(f"   • Possible causes:")
                print(f"     - Audio quality issue")
                print(f"     - Model requires fine-tuning on your domain")
                print(f"     - Multiple speakers with similar acoustic profiles")

        # Save report
        report_path = self.results_dir / f"diarization_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"\n📄 Report saved: {report_path}")
        
        return report


if __name__ == '__main__':
    tester = DiarizationTester()
    report = tester.run_test()
    
    # Exit code: 0 = success, 1 = failure
    accuracy = report.get('metrics', {}).get('accuracy', 0)
    sys.exit(0 if accuracy > 0.5 else 1)
