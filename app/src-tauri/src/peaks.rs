//! Waveform peaks for the Library inspector, read straight from a WAV in Rust so the
//! inspector doesn't start the CLI for every sample it shows.

/// One array of `buckets` peaks per channel, each the loudest absolute sample in its slice
/// of the file, from 0 to 1. PCM (8, 16, 24 or 32 bit) and 32-bit float, plain or
/// WAVE_FORMAT_EXTENSIBLE. Anything else is an error the inspector shows instead.
pub fn wav_peaks(wav: &[u8], buckets: usize) -> Result<Vec<Vec<f32>>, String> {
    if wav.len() < 12 || &wav[0..4] != b"RIFF" || &wav[8..12] != b"WAVE" {
        return Err("not a WAV file".into());
    }
    let u16_at = |b: &[u8], i: usize| u16::from_le_bytes([b[i], b[i + 1]]);
    let mut fmt: Option<(u16, usize, usize)> = None; // (format, channels, bits)
    let mut pos = 12;
    while pos + 8 <= wav.len() {
        let id = &wav[pos..pos + 4];
        let size = u32::from_le_bytes(wav[pos + 4..pos + 8].try_into().unwrap()) as usize;
        let body = &wav[pos + 8..(pos + 8).saturating_add(size).min(wav.len())];
        if id == b"fmt " && body.len() >= 16 {
            let mut format = u16_at(body, 0);
            if format == 0xFFFE && body.len() >= 26 {
                format = u16_at(body, 24); // the sub-format GUID starts with the real format code
            }
            fmt = Some((format, u16_at(body, 2) as usize, u16_at(body, 14) as usize));
        } else if id == b"data" {
            let (format, channels, bits) = fmt.ok_or("the WAV has no format chunk before its audio")?;
            return peaks(body, format, channels, bits, buckets);
        }
        pos += 8 + size + (size & 1);
    }
    Err("the WAV has no audio data".into())
}

fn peaks(data: &[u8], format: u16, channels: usize, bits: usize, buckets: usize) -> Result<Vec<Vec<f32>>, String> {
    let sample: fn(&[u8]) -> f32 = match (format, bits) {
        (1, 8) => |b| (b[0] as f32 - 128.0) / 128.0, // 8-bit WAV is unsigned
        (1, 16) => |b| i16::from_le_bytes([b[0], b[1]]) as f32 / 32768.0,
        (1, 24) => |b| (i32::from_le_bytes([0, b[0], b[1], b[2]]) >> 8) as f32 / 8_388_608.0,
        (1, 32) => |b| i32::from_le_bytes([b[0], b[1], b[2], b[3]]) as f32 / 2_147_483_648.0,
        (3, 32) => |b| f32::from_le_bytes([b[0], b[1], b[2], b[3]]),
        _ => return Err(format!("can't draw this WAV (format {format}, {bits} bit)")),
    };
    if channels == 0 || buckets == 0 {
        return Err("the WAV has no channels".into());
    }
    let width = bits / 8;
    let frames = data.len() / (width * channels);
    let mut out = vec![vec![0f32; buckets]; channels];
    for f in 0..frames {
        let bucket = f * buckets / frames;
        for (c, lane) in out.iter_mut().enumerate() {
            let at = (f * channels + c) * width;
            let v = sample(&data[at..at + width]).abs().min(1.0);
            if v > lane[bucket] {
                lane[bucket] = v;
            }
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::wav_peaks;

    fn wav(format: u16, channels: u16, bits: u16, data: &[u8], extra_chunk: bool) -> Vec<u8> {
        let mut fmt = Vec::new();
        for v in [format, channels] {
            fmt.extend(v.to_le_bytes());
        }
        fmt.extend(8000u32.to_le_bytes());
        fmt.extend((8000 * channels as u32 * bits as u32 / 8).to_le_bytes());
        fmt.extend((channels * bits / 8).to_le_bytes());
        fmt.extend(bits.to_le_bytes());
        let mut chunks = Vec::new();
        let mut chunk = |id: &[u8], body: &[u8]| {
            chunks.extend(id);
            chunks.extend((body.len() as u32).to_le_bytes());
            chunks.extend(body);
            if body.len() % 2 == 1 {
                chunks.push(0);
            }
        };
        chunk(b"fmt ", &fmt);
        if extra_chunk {
            chunk(b"LIST", b"odd"); // odd size: chunks are padded to even lengths
        }
        chunk(b"data", data);
        [b"RIFF".as_slice(), &((4 + chunks.len()) as u32).to_le_bytes(), b"WAVE", &chunks].concat()
    }

    #[test]
    fn each_channel_gets_its_loudest_sample_per_bucket() {
        // Stereo 16-bit, four frames: left is loud then quiet, right the other way round.
        let frames: [(i16, i16); 4] = [(-32768, 0), (16384, 0), (0, 8192), (0, -16384)];
        let data: Vec<u8> = frames.iter().flat_map(|(l, r)| [l.to_le_bytes(), r.to_le_bytes()].concat()).collect();
        let peaks = wav_peaks(&wav(1, 2, 16, &data, true), 2).unwrap();
        assert_eq!(peaks, vec![vec![1.0, 0.0], vec![0.0, 0.5]]);
    }

    #[test]
    fn reads_24_bit_and_float_samples() {
        let data24 = [0x00, 0x00, 0xC0]; // -0.5 as 24-bit
        assert_eq!(wav_peaks(&wav(1, 1, 24, &data24, false), 1).unwrap(), vec![vec![0.5]]);
        let float = 0.25f32.to_le_bytes();
        assert_eq!(wav_peaks(&wav(3, 1, 32, &float, false), 1).unwrap(), vec![vec![0.25]]);
    }

    #[test]
    fn anything_else_is_an_error_not_a_flat_line() {
        assert!(wav_peaks(b"FORM....AIFF", 10).is_err());
        assert!(wav_peaks(&wav(2, 1, 4, &[0; 4], false), 10).unwrap_err().contains("format 2"));
    }
}
