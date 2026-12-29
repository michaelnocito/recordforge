/* Python's random.Random, number for number, so one repeat number makes the
   same list here and in the Python package. MT19937 with Python's seeding. */
class PyRandom {
  constructor(seed) {
    const key = []; let n = BigInt(seed); if (n < 0n) n = -n;
    do { key.push(Number(n & 0xffffffffn)); n >>= 32n; } while (n > 0n);
    const mt = this.mt = new Uint32Array(624); let i, j;
    mt[0] = 19650218; for (i = 1; i < 624; i++) mt[i] = Math.imul(1812433253, mt[i - 1] ^ (mt[i - 1] >>> 30)) + i;
    i = 1; j = 0;
    for (let k = Math.max(624, key.length); k; k--) {
      mt[i] = (mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1664525)) + key[j] + j;
      if (++i >= 624) { mt[0] = mt[623]; i = 1; } if (++j >= key.length) j = 0;
    }
    for (let k = 623; k; k--) { mt[i] = (mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1566083941)) - i; if (++i >= 624) { mt[0] = mt[623]; i = 1; } }
    mt[0] = 0x80000000; this.at = 624;
  }
  next() {
    const mt = this.mt;
    if (this.at >= 624) {
      for (let k = 0; k < 624; k++) { const y = (mt[k] & 0x80000000) | (mt[(k + 1) % 624] & 0x7fffffff); mt[k] = mt[(k + 397) % 624] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0); }
      this.at = 0;
    }
    let y = mt[this.at++]; y ^= y >>> 11; y ^= (y << 7) & 0x9d2c5680; y ^= (y << 15) & 0xefc60000; y ^= y >>> 18; return y >>> 0;
  }
  random() { const a = this.next() >>> 5, b = this.next() >>> 6; return (a * 67108864 + b) / 9007199254740992; }
  below(n) { const bits = 32 - Math.clz32(n); let r = this.next() >>> (32 - bits); while (r >= n) r = this.next() >>> (32 - bits); return r; }
  int(a, b) { return a + this.below(b - a + 1); }
  choice(list) { return list[this.below(list.length)]; }
  shuffle(list) { for (let i = list.length - 1; i > 0; i--) { const j = this.below(i + 1); [list[i], list[j]] = [list[j], list[i]]; } }
  sample(list, k) {
    const n = list.length, out = []; let small = 21; if (k > 5) small += 4 ** Math.ceil(Math.log(k * 3) / Math.log(4));
    if (n <= small) { const pool = [...list]; for (let i = 0; i < k; i++) { const j = this.below(n - i); out.push(pool[j]); pool[j] = pool[n - i - 1]; } return out; }
    const seen = new Set(); for (let i = 0; i < k; i++) { let j = this.below(n); while (seen.has(j)) j = this.below(n); seen.add(j); out.push(list[j]); } return out;
  }
  weighted(list, weights) { const total = weights.reduce((a, b) => a + b, 0), x = this.random() * total; let sum = 0; for (let i = 0; i < list.length - 1; i++) { sum += weights[i]; if (x < sum) return list[i]; } return list[list.length - 1]; }
}
