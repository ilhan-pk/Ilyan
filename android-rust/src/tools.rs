use std::time::{SystemTime, UNIX_EPOCH};

use regex::Regex;

pub struct Tool {
    pub name: &'static str,
    pub description: &'static str,
}

pub struct Skill {
    pub title: &'static str,
    pub prompt: &'static str,
}

pub const SKILLS: &[Skill] = &[
    Skill { title: "Kerala", prompt: "Tell me about Kerala." },
    Skill { title: "Kerala capital", prompt: "What is the capital of Kerala?" },
    Skill { title: "Math", prompt: "What is 345 x 6?" },
    Skill { title: "Equations", prompt: "Solve 3x + 2 = 11" },
    Skill { title: "Percentages", prompt: "What is 15% of 200?" },
    Skill {
        title: "Word problems",
        prompt: "A train travels at 60 km/h for 3 hours. What distance does it cover?",
    },
    Skill { title: "About Ilhan", prompt: "Who is Ilhan?" },
    Skill { title: "HTML & CSS", prompt: "Write a small HTML page with a heading and a button." },
    Skill { title: "Python", prompt: "How do I print hello in Python?" },
    Skill { title: "Concepts", prompt: "Explain photosynthesis in one sentence." },
    Skill { title: "Translate", prompt: "Say 'Good morning' in Malayalam." },
    Skill { title: "Writing", prompt: "Write a short birthday message for a friend." },
    Skill { title: "JavaScript", prompt: "Show me a small Node.js hello world server." },
    Skill { title: "Honesty", prompt: "What can you do?" },
];

pub fn all_tools() -> Vec<Tool> {
    vec![
        Tool { name: "Calculator", description: "Exact sums, products, powers and percentages" },
        Tool { name: "Equations", description: "Solves simple linear equations for x" },
        Tool { name: "Clock", description: "Knows today's date and the time in Kerala" },
        Tool { name: "Kerala", description: "Facts about Kerala and its districts" },
        Tool { name: "Coding", description: "HTML, CSS, JavaScript, Node.js, Python, PHP, Java, Kotlin" },
        Tool { name: "Writing", description: "Messages, emails, captions and ideas" },
        Tool { name: "Translation", description: "English, Malayalam and Hindi" },
        Tool { name: "Voice", description: "Talk to Ilyan and hear answers spoken out loud" },
    ]
}

/// Current IST date/time computed without platform dependencies.
pub fn clock_line() -> String {
    let secs = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0);
    let ist = secs + 5 * 3600 + 30 * 60;
    let days = ist.div_euclid(86400);
    let sod = ist.rem_euclid(86400);
    let hour24 = (sod / 3600) as u32;
    let minute = ((sod % 3600) / 60) as u32;
    let (year, month, day) = civil_from_days(days);
    let weekdays = ["Thursday", "Friday", "Saturday", "Sunday", "Monday", "Tuesday", "Wednesday"];
    // 1970-01-01 was a Thursday.
    let weekday = weekdays[(days.rem_euclid(7)) as usize];
    let months = [
        "January", "February", "March", "April", "May", "June", "July", "August", "September",
        "October", "November", "December",
    ];
    let ampm = if hour24 >= 12 { "PM" } else { "AM" };
    let mut hour12 = hour24 % 12;
    if hour12 == 0 {
        hour12 = 12;
    }
    format!(
        "Current date and time: {}, {} {} {}, {}:{:02} {} (IST, Malappuram, Kerala).",
        weekday,
        day,
        months[(month - 1).clamp(0, 11) as usize],
        year,
        hour12,
        minute,
        ampm
    )
}

fn civil_from_days(z: i64) -> (i64, i64, i64) {
    let z = z + 719468;
    let era = if z >= 0 { z } else { z - 146096 } / 146097;
    let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    (if m <= 2 { y + 1 } else { y }, m, d)
}

pub fn tool_prompt() -> String {
    let names: Vec<&str> = all_tools().iter().map(|t| t.name).collect();
    format!(
        "{}\nYou have these tools: {}.",
        clock_line(),
        names.join(", ")
    )
}

/// Returns an exact answer when the question is pure maths, otherwise None.
pub fn answer(prompt: &str) -> Option<String> {
    let q = prompt
        .trim()
        .trim_end_matches(|c| c == '.' || c == '?' || c == '!' || c == ' ')
        .to_string();
    if q.chars().count() > 80 || q.is_empty() {
        return None;
    }
    solve_equation(&q).or_else(|| arithmetic(&q))
}

fn parse_num(s: &str) -> Option<f64> {
    let t = s.trim().replace(' ', "");
    if t.is_empty() {
        return None;
    }
    let v: f64 = t.parse().ok()?;
    if v.is_finite() { Some(v) } else { None }
}

/// Solves simple linear equations like 3x + 2 = 11 for x.
fn solve_equation(raw: &str) -> Option<String> {
    let lower = raw.to_lowercase();
    let mut s = lower.as_str();
    for prefix in ["solve for x", "solve"] {
        if let Some(rest) = s.strip_prefix(prefix) {
            let rest = rest.trim_start_matches(|c: char| c == ':' || c.is_whitespace());
            if rest.contains('=') {
                s = rest;
            }
            break;
        }
    }
    if !s.contains('=') || !s.contains('x') {
        return None;
    }
    let (lhs, rhs) = s.split_once('=')?;
    if rhs.contains('x') {
        return None;
    }
    let clean_lhs: String = lhs
        .chars()
        .filter(|c| !c.is_whitespace() && *c != '*')
        .collect();
    let xi = clean_lhs.find('x')?;
    if clean_lhs[xi + 1..].contains('x') {
        return None;
    }
    let a = match &clean_lhs[..xi] {
        "" | "+" => 1.0,
        "-" => -1.0,
        other => parse_num(other)?,
    };
    if a == 0.0 {
        return None;
    }
    let rest = &clean_lhs[xi + 1..];
    let b = if rest.is_empty() {
        0.0
    } else {
        // Allow a missing number after '+'/'-'? Treat as error.
        let t = rest.replace('+', "");
        parse_num(&t)?
    };
    let c = parse_num(rhs)?;
    let x = (c - b) / a;
    if !x.is_finite() {
        return None;
    }
    let sign_b = if b >= 0.0 {
        format!("+ {}", fmt(b))
    } else {
        format!("- {}", fmt(-b))
    };
    let sign_b_no_zero = if b == 0.0 {
        String::new()
    } else {
        format!(" {}", sign_b)
    };
    let x_text = fmt(x);
    let check = a * x + b;
    Some(format!(
        "x = {}\nCheck: {} × {}{} = {}",
        x_text,
        fmt(a),
        x_text,
        sign_b_no_zero,
        fmt(check)
    ))
}

pub fn fmt(v: f64) -> String {
    if (v - v.round()).abs() < 1e-9 && v.abs() < 1e15 {
        format!("{}", v.round() as i64)
    } else {
        let s = format!("{:.4}", v);
        let s = s.trim_end_matches('0').trim_end_matches('.');
        s.to_string()
    }
}

pub fn arithmetic(raw_input: &str) -> Option<String> {
    let mut text = raw_input
        .trim()
        .to_lowercase()
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ");
    let prefixes = [
        "what is",
        "what's",
        "whats",
        "calculate",
        "compute",
        "evaluate",
        "how much is",
        "how many is",
        "solve",
        "tell me",
        "find",
    ];
    for p in prefixes {
        if let Some(rest) = text.strip_prefix(p) {
            if rest.starts_with(' ') {
                text = rest.trim().to_string();
                break;
            }
        }
    }
    text = text
        .trim_end_matches(|c| c == '?' || c == '.' || c == '!' || c == ' ')
        .to_string();
    let has_operator = text.chars().any(|c| matches!(c, '+' | '-' | '*' | '/' | '^' | '%'))
        || Regex::new(r"\d\s*x\s*\d").unwrap().is_match(&text);
    if !has_operator {
        return None;
    }
    text = text
        .replace("multiplied by", "*")
        .replace("multiply by", "*")
        .replace("multiply", "*")
        .replace("times", "*")
        .replace("divided by", "/")
        .replace("divide by", "/")
        .replace("plus", "+")
        .replace("minus", "-")
        .replace("percentage of", "% of")
        .replace("percent of", "% of")
        .replace('×', "*")
        .replace('÷', "/")
        .replace('−', "-")
        .replace('–', "-");

    // "15% of 200" -> "((15/100)*200)"
    let pct_of = Regex::new(r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)").unwrap();
    text = pct_of
        .replace_all(&text, "(($1/100)*$2)")
        .into_owned();
    // "6 x 7" or "2.5 x 4" -> multiplication (only digit x digit patterns).
    let x_mult = Regex::new(r"(\d)\s*x\s*(\d)").unwrap();
    text = x_mult.replace_all(&text, "$1*$2").into_owned();
    let text: String = text.chars().filter(|c| !c.is_whitespace()).collect();

    if text.is_empty() || text.len() > 80 {
        return None;
    }
    let allowed = Regex::new(r"^[0-9+\-*/^().%]+$").unwrap();
    if !allowed.is_match(&text) || !text.chars().any(|c| c.is_ascii_digit()) {
        return None;
    }
    // A trailing % on a number ("50%") means /100.
    let trailing_pct = Regex::new(r"(\d+(?:\.\d+)?)%").unwrap();
    let text = trailing_pct.replace_all(&text, "($1/100)").into_owned();

    let value = Parser::new(&text).parse().ok()?;
    if !value.is_finite() {
        return None;
    }
    Some(format!("Answer: {}", fmt(value)))
}

struct Parser<'a> {
    bytes: &'a [u8],
    i: usize,
}

impl<'a> Parser<'a> {
    fn new(s: &'a str) -> Self {
        Self { bytes: s.as_bytes(), i: 0 }
    }
    fn peek(&self) -> u8 {
        *self.bytes.get(self.i).unwrap_or(&0)
    }
    fn parse(mut self) -> Result<f64, ()> {
        let v = self.expr()?;
        if self.i != self.bytes.len() {
            return Err(());
        }
        Ok(v)
    }
    fn expr(&mut self) -> Result<f64, ()> {
        let mut v = self.term()?;
        loop {
            match self.peek() {
                b'+' => {
                    self.i += 1;
                    v += self.term()?;
                }
                b'-' => {
                    self.i += 1;
                    v -= self.term()?;
                }
                _ => return Ok(v),
            }
        }
    }
    fn term(&mut self) -> Result<f64, ()> {
        let mut v = self.power()?;
        loop {
            match self.peek() {
                b'*' => {
                    self.i += 1;
                    v *= self.power()?;
                }
                b'/' => {
                    self.i += 1;
                    v /= self.power()?;
                }
                _ => return Ok(v),
            }
        }
    }
    fn power(&mut self) -> Result<f64, ()> {
        let base = self.unary()?;
        if self.peek() == b'^' {
            self.i += 1;
            return Ok(base.powf(self.power()?));
        }
        Ok(base)
    }
    fn unary(&mut self) -> Result<f64, ()> {
        match self.peek() {
            b'+' => {
                self.i += 1;
                self.unary()
            }
            b'-' => {
                self.i += 1;
                Ok(-self.unary()?)
            }
            _ => self.atom(),
        }
    }
    fn atom(&mut self) -> Result<f64, ()> {
        if self.peek() == b'(' {
            self.i += 1;
            let v = self.expr()?;
            if self.peek() != b')' {
                return Err(());
            }
            self.i += 1;
            return Ok(v);
        }
        let start = self.i;
        while self.i < self.bytes.len()
            && (self.bytes[self.i].is_ascii_digit() || self.bytes[self.i] == b'.')
        {
            self.i += 1;
        }
        if start == self.i {
            return Err(());
        }
        std::str::from_utf8(&self.bytes[start..self.i])
            .map_err(|_| ())?
            .parse::<f64>()
            .map_err(|_| ())
    }
}
