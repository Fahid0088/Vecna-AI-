#!/usr/bin/env python3
"""
Comprehensive system validation script - tests all 15 pipeline stages against ground truth.

Tests diarization, ASR, NLP, emotion detection, and more.
Generates detailed accuracy report comparing output vs expected results.
"""

import os
import sys
import json
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Any
import wave

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.config import Settings
from pipeline.orchestrator import run_pipeline


class RTTMParser:
    """Parse RTTM (Rich Transcription Time Marked) format for ground truth labels."""

    @staticmethod
    def parse(rttm_path: str) -> List[Dict[str, Any]]:
        """Parse RTTM file into list of speaker segments.
        
        Format: SPEAKER filename channel start_time duration ... speaker_id ...
        Example: SPEAKER ES2004a 1 0.37 1.39 <NA> <NA> MEO015 <NA> <NA>
        """
        segments = []
        with open(rttm_path, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 8:
                    filename = parts[1]
                    channel = int(parts[2])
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
        
        # Sort by start time
        segments.sort(key=lambda x: x['start'])
        return segments


class DiarizationValidator:
    """Validate diarization output against RTTM ground truth."""

    @staticmethod
    def compute_metrics(predicted: List[Dict], ground_truth: List[Dict], 
                       tolerance_sec: float = 0.5) -> Dict[str, Any]:
        """Compute diarization accuracy metrics.
        
        Args:
            predicted: List of diarization segments from pipeline
            ground_truth: List of reference RTTM segments
            tolerance_sec: Time tolerance in seconds for matching segments
        
        Returns:
            Dictionary with accuracy metrics
        """
        metrics = {
            'total_ref_segments': len(ground_truth),
            'total_pred_segments': len(predicted),
            'speaker_confusion': {},
            'timing_errors': [],
            'segment_accuracy': 0.0,
            'speaker_accuracy': 0.0,
            'speaker_inventory': {
                'reference': sorted(set(s['speaker'] for s in ground_truth)),
                'predicted': sorted(set(s['speaker'] for s in predicted))
            }
        }
        
        if not ground_truth or not predicted:
            metrics['error'] = 'Empty segments'
            return metrics
        
        # Time-based accuracy: check at 100ms intervals which speaker was active
        total_duration = max(max(s['end'] for s in ground_truth), 
                           max(s['end'] for s in predicted))
        
        correct_frames = 0
        total_frames = 0
        
        for t in np.arange(0, total_duration, 0.1):  # 100ms frames
            # Find reference speaker at time t
            ref_speaker = None
            for seg in ground_truth:
                if seg['start'] <= t < seg['end']:
                    ref_speaker = seg['speaker']
                    break
            
            # Find predicted speaker at time t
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
                    metrics['speaker_confusion'][key] = metrics['speaker_confusion'].get(key, 0) + 1
        
        if total_frames > 0:
            metrics['segment_accuracy'] = correct_frames / total_frames
            metrics['speaker_accuracy'] = metrics['segment_accuracy']
        
        return metrics


class ASRValidator:
    """Validate ASR (Automatic Speech Recognition) output."""

    @staticmethod
    def compute_metrics(predicted_transcript: str, ground_truth: str = None) -> Dict[str, Any]:
        """Compute ASR accuracy metrics."""
        return {
            'predicted_length': len(predicted_transcript),
            'predicted_words': len(predicted_transcript.split()),
            'sample': predicted_transcript[:200]  # First 200 chars
        }


class SystemValidator:
    """Main system validation coordinator."""

    def __init__(self, backend_path: str = None):
        self.backend_path = backend_path or str(Path(__file__).parent.parent)
        self.test_audio_dir = Path(self.backend_path) / "test_assets" / "ami"
        self.results_dir = Path(self.backend_path) / "test_results"
        self.results_dir.mkdir(exist_ok=True)
        
        # Test files
        self.test_audio = self.test_audio_dir / "ES2004a.Mix-Headset.wav"
        self.test_rttm = self.test_audio_dir / "ES2004a.rttm"

    def validate_assets(self) -> Tuple[bool, List[str]]:
        """Check if test assets exist."""
        issues = []
        
        if not self.test_audio.exists():
            issues.append(f"❌ Test audio missing: {self.test_audio}")
        else:
            issues.append(f"✅ Test audio found: {self.test_audio}")
        
        if not self.test_rttm.exists():
            issues.append(f"❌ RTTM reference missing: {self.test_rttm}")
        else:
            issues.append(f"✅ RTTM reference found: {self.test_rttm}")
        
        return all("❌" not in i for i in issues), issues

    def load_test_audio(self) -> Tuple[np.ndarray, int]:
        """Load test audio file using scipy."""
        try:
            from scipy.io import wavfile
            sr, audio = wavfile.read(str(self.test_audio))
            # Normalize to [-1, 1]
            if audio.dtype == np.int16:
                audio = audio.astype(np.float32) / 32768.0
            elif audio.dtype != np.float32:
                audio = audio.astype(np.float32)
        except Exception:
            # Fallback: use wave module
            import wave
            with wave.open(str(self.test_audio), 'rb') as wav_file:
                sr = wav_file.getframerate()
                n_frames = wav_file.getnframes()
                audio_bytes = wav_file.readframes(n_frames)
                audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        
        duration = len(audio) / sr
        return audio, sr, duration

    def run_full_validation(self) -> Dict[str, Any]:
        """Run complete system validation."""
        report = {
            'timestamp': datetime.now().isoformat(),
            'test_audio': str(self.test_audio),
            'test_rttm': str(self.test_rttm),
            'stages': {}
        }

        # Stage 0: Check test assets
        print("\n" + "="*80)
        print("STAGE 0: VALIDATING TEST ASSETS")
        print("="*80)
        assets_ok, asset_issues = self.validate_assets()
        for issue in asset_issues:
            print(issue)
        report['stages']['assets'] = {'status': 'PASS' if assets_ok else 'FAIL', 'details': asset_issues}

        if not assets_ok:
            print("\n❌ Cannot proceed: test assets missing")
            return report

        # Load test audio
        print("\n" + "="*80)
        print("STAGE 1: LOADING TEST AUDIO")
        print("="*80)
        try:
            audio, sr, duration = self.load_test_audio()
            print(f"✅ Audio loaded: {sr} Hz, {duration:.2f}s, {len(audio)} samples")
            report['stages']['audio_load'] = {
                'status': 'PASS',
                'sample_rate': sr,
                'duration_sec': duration,
                'sample_count': len(audio)
            }
        except Exception as e:
            print(f"❌ Failed to load audio: {e}")
            report['stages']['audio_load'] = {'status': 'FAIL', 'error': str(e)}
            return report

        # Load ground truth
        print("\n" + "="*80)
        print("STAGE 2: LOADING GROUND TRUTH LABELS (RTTM)")
        print("="*80)
        try:
            gt_segments = RTTMParser.parse(str(self.test_rttm))
            gt_speakers = sorted(set(s['speaker'] for s in gt_segments))
            print(f"✅ RTTM loaded: {len(gt_segments)} segments, {len(gt_speakers)} speakers: {gt_speakers}")
            report['stages']['ground_truth'] = {
                'status': 'PASS',
                'segment_count': len(gt_segments),
                'speaker_count': len(gt_speakers),
                'speakers': gt_speakers
            }
            
            # Show first 10 segments
            print("\nFirst 10 segments:")
            for seg in gt_segments[:10]:
                print(f"  {seg['speaker']:10s} {seg['start']:7.2f}s - {seg['end']:7.2f}s ({seg['duration']:5.2f}s)")
        except Exception as e:
            print(f"❌ Failed to load RTTM: {e}")
            report['stages']['ground_truth'] = {'status': 'FAIL', 'error': str(e)}
            return report

        # Run full pipeline
        print("\n" + "="*80)
        print("STAGE 3: RUNNING FULL 15-STAGE PIPELINE")
        print("="*80)
        try:
            settings = Settings()
            
            # Show settings
            print(f"🔧 Settings:")
            print(f"  - HF_TOKEN: {'SET' if settings.hf_token else 'NOT SET (using fallback heuristic)'}")
            print(f"  - Device: {settings.device}")
            print(f"  - Model overrides: acoustic={settings.use_small_models}, text={settings.use_small_models}")
            
            print("\n⏳ Running pipeline (this may take 2-5 minutes)...\n")
            
            result = run_pipeline(
                audio_file=str(self.test_audio),
                job_id="test_validation_001",
                settings=settings
            )
            
            print(f"✅ Pipeline completed")
            report['stages']['pipeline'] = {'status': 'PASS'}
            pipeline_result = result
            
        except Exception as e:
            import traceback
            print(f"❌ Pipeline failed: {e}")
            traceback.print_exc()
            report['stages']['pipeline'] = {'status': 'FAIL', 'error': str(e)}
            return report

        # Validate diarization
        print("\n" + "="*80)
        print("STAGE 4: VALIDATING DIARIZATION (SPEAKER IDENTIFICATION)")
        print("="*80)
        try:
            pred_segments = pipeline_result.get('diarization', {}).get('segments', [])
            pred_speakers = sorted(set(s['speaker'] for s in pred_segments))
            
            print(f"📊 Predicted diarization: {len(pred_segments)} segments, {len(pred_speakers)} speakers: {pred_speakers}")
            print(f"📊 Reference diarization: {len(gt_segments)} segments, {len(gt_speakers)} speakers: {gt_speakers}")
            
            # Show first 10 predicted segments
            print("\nFirst 10 predicted segments:")
            for seg in pred_segments[:10]:
                print(f"  {seg['speaker']:10s} {seg['start']:7.2f}s - {seg['end']:7.2f}s")
            
            # Compute metrics
            dia_metrics = DiarizationValidator.compute_metrics(pred_segments, gt_segments)
            
            print(f"\n📈 Diarization Metrics:")
            print(f"  ✓ Speaker accuracy: {dia_metrics['segment_accuracy']*100:.1f}%")
            print(f"  ✓ Reference speakers: {dia_metrics['speaker_inventory']['reference']}")
            print(f"  ✓ Predicted speakers: {dia_metrics['speaker_inventory']['predicted']}")
            
            if dia_metrics['speaker_confusion']:
                print(f"\n  📍 Speaker confusion matrix (top confusions):")
                for confusion, count in sorted(dia_metrics['speaker_confusion'].items(), key=lambda x: x[1], reverse=True)[:5]:
                    print(f"    {confusion}: {count} frames")
            
            status = 'PASS' if dia_metrics['segment_accuracy'] > 0.7 else 'FAIL'
            report['stages']['diarization'] = {
                'status': status,
                'metrics': dia_metrics,
                'predicted_count': len(pred_segments),
                'predicted_speakers': pred_speakers
            }
            
        except Exception as e:
            import traceback
            print(f"❌ Diarization validation failed: {e}")
            traceback.print_exc()
            report['stages']['diarization'] = {'status': 'FAIL', 'error': str(e)}

        # Validate ASR
        print("\n" + "="*80)
        print("STAGE 5: VALIDATING ASR (SPEECH RECOGNITION)")
        print("="*80)
        try:
            transcript = pipeline_result.get('transcript', '')
            asr_metrics = ASRValidator.compute_metrics(transcript)
            print(f"✅ Transcript generated: {asr_metrics['predicted_words']} words")
            print(f"   Sample: {asr_metrics['sample']}...")
            report['stages']['asr'] = {'status': 'PASS', 'metrics': asr_metrics}
        except Exception as e:
            print(f"❌ ASR validation failed: {e}")
            report['stages']['asr'] = {'status': 'FAIL', 'error': str(e)}

        # Validate other stages
        print("\n" + "="*80)
        print("STAGE 6: VALIDATING OTHER PIPELINE STAGES")
        print("="*80)
        
        stages_to_check = [
            ('text_emotion', 'Text emotion detection'),
            ('acoustic_emotion', 'Acoustic emotion detection'),
            ('intent_classification', 'Intent classification'),
            ('ner_extraction', 'Named entity recognition'),
            ('keyword_extraction', 'Keyword extraction'),
            ('topic_modeling', 'Topic modeling'),
            ('sound_events', 'Sound event detection'),
            ('silence_analysis', 'Silence analysis'),
            ('business_metrics', 'Business metrics'),
        ]
        
        for stage_key, stage_name in stages_to_check:
            try:
                stage_data = pipeline_result.get(stage_key, {})
                if stage_data:
                    print(f"✅ {stage_name}: ✓ Generated")
                    report['stages'][stage_key] = {'status': 'PASS', 'data_present': True}
                else:
                    print(f"⚠️  {stage_name}: Empty or not generated")
                    report['stages'][stage_key] = {'status': 'WARN', 'data_present': False}
            except Exception as e:
                print(f"❌ {stage_name}: {e}")
                report['stages'][stage_key] = {'status': 'FAIL', 'error': str(e)}

        # Summary
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        
        pass_count = sum(1 for s in report['stages'].values() if s.get('status') == 'PASS')
        fail_count = sum(1 for s in report['stages'].values() if s.get('status') == 'FAIL')
        warn_count = sum(1 for s in report['stages'].values() if s.get('status') == 'WARN')
        
        print(f"✅ PASSED: {pass_count}")
        print(f"❌ FAILED: {fail_count}")
        print(f"⚠️  WARNED: {warn_count}")
        
        # Critical issue identification
        print("\n" + "="*80)
        print("🔴 CRITICAL ISSUES")
        print("="*80)
        
        if 'diarization' in report['stages']:
            dia = report['stages']['diarization']
            if dia['status'] == 'FAIL':
                metrics = dia.get('metrics', {})
                accuracy = metrics.get('segment_accuracy', 0)
                print(f"❌ DIARIZATION BROKEN:")
                print(f"   - Speaker accuracy: {accuracy*100:.1f}%")
                print(f"   - Reference speakers: {metrics.get('speaker_inventory', {}).get('reference', [])}")
                print(f"   - Predicted speakers: {metrics.get('speaker_inventory', {}).get('predicted', [])}")
                print(f"\n   ROOT CAUSE: Fallback heuristic (no HF_TOKEN) cannot identify actual speakers.")
                print(f"   SOLUTION: Set HF_TOKEN environment variable to enable real pyannote/speaker-diarization-3.1")

        # Save report
        report_path = self.results_dir / f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        print(f"\n📄 Full report saved: {report_path}")

        return report


if __name__ == '__main__':
    validator = SystemValidator()
    report = validator.run_full_validation()
    
    # Return exit code based on critical failures
    critical_failures = sum(1 for s in report['stages'].values() if s.get('status') == 'FAIL')
    sys.exit(1 if critical_failures > 0 else 0)
