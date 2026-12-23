# Xvn standard library

**177 importable modules.** Import by name:

```xvn
import statistics;
print(statistics.mean([1, 2, 3]));

import stdlib;
print(stdlib.count());            // total modules
print(stdlib.describe("slug"));   // what a module does
print(stdlib.search("median"));   // find modules by keyword
```

Pure modules are allowed in `--sandbox` mode; filesystem/process/
network modules (marked **system**) are denied there. Every module
also carries its description at runtime as `<module>.doc`.

## Core

### `bytes`

Bytes from/to string, hex, slice and concat.

### `crypto`

Hashes, HMAC, base64/hex, random bytes, PBKDF2.

### `csv`

CSV parse, parse-to-maps and stringify.

### `dns` · **system** (not in sandbox)

DNS lookup, resolve and reverse lookup.

### `file` · **system** (not in sandbox)

Alias of fs: read/write/exists.

### `fs` · **system** (not in sandbox)

Read/write/exists for text files.

### `http` · **system** (not in sandbox)

Simple HTTP GET returning body text.

### `json`

JSON parse and stringify.

### `math`

Pi, e, sqrt, trig, log, pow and rounding.

### `net` · **system** (not in sandbox)

Sockets, HTTP client/server and port checks.

### `os` · **system** (not in sandbox)

Args, env, cwd, listdir, mkdir, exec, platform.

### `random`

Random int/float/choice with seeding.

### `regex`

Regex test/search/groups/findall/replace/split.

### `sqlite` · **system** (not in sandbox)

SQLite open/execute/query.

### `stdlib`

Catalogue of every module: list, count, describe, search.

Functions: `by_category`, `catalogue`, `categories`, `count`, `describe`, `list`, `sandbox_safe`, `search`

### `string`

Upper/lower/trim/split/join/contains/replace.

### `struct`

Binary pack/unpack with format strings.

### `sys` · **system** (not in sandbox)

Argv, exit, platform and version.

### `thread` · **system** (not in sandbox)

Spawn/join threads and parallel_map.

### `time`

Current time and sleep.

## Math

### `algebra`

Equations, polynomials, slope, midpoint and clamping.

Functions: `clamp`, `discriminant`, `distance`, `eval_poly`, `lerp`, `linear`, `midpoint`, `quadratic`, `sign`, `slope`

### `angles`

Angle normalisation, bearings, compass points and DMS.

Functions: `compass`, `difference_deg`, `dms`, `from_bearing`, `from_dms`, `normalize_deg`, `normalize_rad`, `to_bearing`

### `calculus`

Numeric derivative, integral, limit and Newton root-finding.

Functions: `derivative`, `integral`, `limit`, `newton_root`, `tangent_slope`

### `coordinates`

Haversine distance, bearing and destination on Earth.

Functions: `bearing_deg`, `destination`, `haversine_km`, `midpoint`, `to_radians_pair`, `valid_lat`, `valid_lon`

### `fractions`

Exact fraction arithmetic as [numerator, denominator].

Functions: `add`, `div`, `from_decimal`, `make`, `mul`, `simplify`, `sub`, `to_decimal`, `to_string`

### `geometry`

Areas, volumes and Pythagoras for common shapes.

Functions: `circle_area`, `circle_circumference`, `cone_volume`, `cylinder_volume`, `heron`, `hypotenuse`, `polygon_area`, `pythagoras_leg`, `rectangle_area`, `rectangle_perimeter`, `sphere_area`, `sphere_volume`, `triangle_area`

### `interpolation`

Lerp, range mapping, easing and point interpolation.

Functions: `ease_in`, `ease_in_out`, `ease_out`, `inverse`, `linear`, `map_range`, `points`, `smoothstep`

### `matrix`

Matrix add/multiply/transpose/determinant helpers.

Functions: `add`, `col_sums`, `determinant2`, `identity`, `multiply`, `row_sums`, `scale`, `sub`, `trace`, `transpose`

### `number_theory`

Primes, factors, gcd/lcm, Fibonacci and Collatz.

Functions: `collatz`, `digital_root`, `divisors`, `fib_list`, `fibonacci`, `gcd`, `is_perfect`, `is_prime`, `lcm`, `modpow`, `prime_factors`, `primes_upto`, `totient`

### `percentages`

Percent of, change, discount, markup and margin maths.

Functions: `change`, `decrease`, `discount_price`, `increase`, `margin_percent`, `markup_price`, `of`, `split`, `what_percent`

### `probability`

Combinatorics and binomial/Poisson/normal distributions.

Functions: `binomial_cdf`, `binomial_pmf`, `birthday_collision`, `combinations`, `expected_value`, `factorial`, `from_odds`, `normal_cdf`, `normal_pdf`, `odds`, `permutations`, `poisson_pmf`

### `sequences`

Arithmetic/geometric sequences and series sums.

Functions: `arithmetic`, `arithmetic_sum`, `cubes`, `differences`, `evens`, `geometric`, `geometric_sum`, `odds`, `squares`, `triangular`

### `statistics`

Mean, median, spread, quantiles, correlation, regression.

Functions: `correlation`, `iqr`, `linear_regression`, `mean`, `median`, `mode`, `modes`, `percentile`, `pstdev`, `quantile`, `quartiles`, `range`, `stdev`, `summary`, `variance`, `zscore`

### `trigonometry`

Degree-based trig and triangle laws.

Functions: `acos_deg`, `asin_deg`, `atan2_deg`, `cos_deg`, `deg_to_rad`, `law_of_cosines_side`, `law_of_sines_side`, `rad_to_deg`, `sin_deg`, `tan_deg`

### `units`

Metric/imperial, temperature, speed and human-size conversions.

Functions: `bytes_human`, `celsius_to_fahrenheit`, `celsius_to_kelvin`, `convert`, `fahrenheit_to_celsius`, `kinds`, `kmh_to_ms`, `metres_human`, `ms_to_kmh`, `seconds_human`

### `vectors`

Vector arithmetic, dot/cross products and angles.

Functions: `add`, `angle_deg`, `cross`, `distance`, `dot`, `lerp`, `magnitude`, `normalize`, `scale`, `sub`

## Text

### `caesar`

Caesar cipher, ROT13 and Atbash.

Functions: `atbash`, `decode`, `encode`, `rot13`

### `case`

snake/kebab/camel/Pascal/CONSTANT case conversion.

Functions: `camel`, `constant`, `kebab`, `pascal`, `sentence`, `snake`, `words`

### `edit_distance`

Levenshtein, similarity, closest match and anagrams.

Functions: `closest`, `common_prefix`, `common_suffix`, `hamming`, `is_anagram`, `levenshtein`, `similarity`

### `morse`

Morse code encode/decode.

Functions: `code_for`, `decode`, `encode`

### `nato`

NATO phonetic alphabet spelling.

Functions: `alphabet`, `spell`, `word_for`

### `number_words`

Numbers (and money) spelled out in English words.

Functions: `money_words`, `to_words`

### `pluralize`

English plurals, singulars, ordinals and articles.

Functions: `article`, `count_label`, `ordinal`, `plural`, `singular`

### `readability`

Syllables, Flesch ease, grade level and reading time.

Functions: `flesch_reading_ease`, `grade_level`, `reading_time_minutes`, `speaking_time_minutes`, `syllables`

### `roman`

Roman numeral conversion and validation.

Functions: `from_roman`, `is_roman`, `to_roman`

### `sentences`

Sentence splitting, counting and averages.

Functions: `average_words`, `count`, `ensure_period`, `first`, `last`, `split`

### `slug`

URL slugs: make, validate, title-case, de-duplicate.

Functions: `is_slug`, `make`, `to_title`, `unique`

### `soundex`

Soundex phonetic codes and sounds-like comparison.

Functions: `code`, `sounds_like`

### `text`

Reverse, count, clean and inspect strings.

Functions: `capitalize`, `center`, `char_frequency`, `count_chars`, `count_lines`, `count_words`, `is_palindrome`, `only_digits`, `only_letters`, `remove_punctuation`, `repeat`, `reverse`, `strip_accents`, `swapcase`, `title`

### `words`

Word splitting, frequencies, longest and initials.

Functions: `acronym`, `average_length`, `frequencies`, `initials`, `longest`, `most_common`, `split`, `unique`

### `wrap`

Text wrapping, indenting, truncating and padding.

Functions: `dedent`, `indent`, `lines`, `pad_left`, `pad_right`, `truncate`, `wrap`, `zero_pad`

## Data structures

### `cache`

LRU cache with capacity eviction.

Functions: `clear`, `get`, `has`, `keys`, `new`, `put`, `remove`, `size`

### `counter`

Frequency counting, most/least common and percentages.

Functions: `count`, `least_common`, `most_common`, `percentages`, `total`, `unique_count`

### `dicts`

Pick/omit/merge/invert maps and dotted-path access.

Functions: `defaults`, `filter`, `flatten`, `from_pairs`, `get_path`, `invert`, `map_keys`, `map_values`, `merge`, `omit`, `pick`, `sum_values`, `to_pairs`

### `graph`

BFS/DFS traversal and shortest path on adjacency maps.

Functions: `bfs`, `degree`, `dfs`, `edges`, `is_connected`, `nodes`, `reverse`, `shortest_path`

### `heap`

Min-heap push/pop and smallest/largest selection.

Functions: `heapify`, `largest`, `merge_sorted`, `new`, `peek`, `pop`, `push`, `smallest`

### `lists`

Chunk, flatten, group, partition and transform lists.

Functions: `chunk`, `compact`, `count_by`, `deep_flatten`, `difference`, `drop`, `duplicates`, `first`, `flatten`, `group_by`, `intersection`, `last`, `max_by`, `min_by`, `partition`, `range_list`, `rotate`, `sort_by`, `sum_by`, `take`, `union`, `unique`, `unzip`, `window`, `zip`

### `queue`

FIFO and priority queues on a list.

Functions: `dequeue`, `enqueue`, `front`, `is_empty`, `new`, `priority_dequeue`, `priority_enqueue`, `size`

### `searching`

Linear/binary search and predicate find/count.

Functions: `all`, `any`, `binary`, `count_if`, `find_all`, `find_if`, `insertion_point`, `linear`

### `sets`

Set union/intersection/difference and Jaccard similarity.

Functions: `difference`, `from_list`, `intersection`, `is_disjoint`, `is_subset`, `is_superset`, `jaccard`, `symmetric_difference`, `union`

### `sorting`

Bubble/insertion/selection/quick/merge and natural sort.

Functions: `bubble`, `insertion`, `is_sorted`, `merge`, `natural`, `quick`, `selection`, `sort_by`

### `stack`

LIFO stack on a list.

Functions: `clear`, `is_empty`, `new`, `peek`, `pop`, `push`, `size`

### `table`

Row tables: columns, filter, group, pivot, Markdown export.

Functions: `column`, `filter`, `from_rows`, `group_by`, `headers`, `pivot_sum`, `sort_by`, `sum_column`, `to_markdown`

### `tree`

Tree nodes: walk, find, depth, leaves and values.

Functions: `count`, `depth`, `find`, `leaves`, `node`, `values`, `walk`

### `trie`

Prefix trie: insert, search and completions.

Functions: `completions`, `from_words`, `has_prefix`, `insert`, `new`, `search`

## Encoding & formats

### `bits`

Bitwise ops, shifts, binary/octal/hex number conversion.

Functions: `and`, `count_ones`, `from_binary`, `from_hex`, `from_octal`, `is_power_of_two`, `not`, `or`, `rotate_left`, `shift_left`, `shift_right`, `to_binary`, `to_hex`, `to_octal`, `xor`

### `checksum`

CRC32, Adler32, Luhn, ISBN and EAN-13 validation.

Functions: `adler32`, `crc32`, `ean13_valid`, `isbn10_valid`, `isbn13_valid`, `luhn_check_digit`, `luhn_valid`, `sum_bytes`

### `compression`

zlib/gzip/bz2/lzma compress and decompress.

Functions: `bz2_compress`, `bz2_decompress`, `gzip_compress`, `gzip_decompress`, `lzma_compress`, `lzma_decompress`, `ratio`, `zlib_compress`, `zlib_decompress`

### `encoding`

Base64/32/16, hex, binary and UTF-8 encode/decode.

Functions: `base16_encode`, `base32_decode`, `base32_encode`, `base64_decode`, `base64_encode`, `base64_url_decode`, `base64_url_encode`, `binary_decode`, `binary_encode`, `hex_decode`, `hex_encode`, `utf8_decode`, `utf8_encode`

### `envfile`

.env file parse, stringify and secret masking.

Functions: `mask`, `parse`, `stringify`

### `ini`

INI config file parse and stringify.

Functions: `parse`, `stringify`

### `json_tools`

JSON parse/pretty/path access/deep keys/flatten.

Functions: `flatten`, `get_path`, `is_valid`, `keys_deep`, `parse`, `pretty`, `size_bytes`, `stringify`

### `jsonpath`

Dotted/bracket path lookup into nested data.

Functions: `get`, `has`, `paths`

### `markdown`

Build Markdown: headings, lists, links, tables, code.

Functions: `bold`, `code`, `code_block`, `heading`, `headings`, `image`, `italic`, `link`, `list`, `ordered_list`, `quote`, `strip`, `table`

### `semver`

Semantic version parse, compare, bump and range checks.

Functions: `bump_major`, `bump_minor`, `bump_patch`, `compare`, `is_valid`, `parse`, `satisfies_caret`, `satisfies_tilde`, `sort`

### `uuids`

UUID generation, validation and deterministic namespace UUIDs.

Functions: `is_valid`, `namespace_dns`, `namespace_url`, `new`, `nil`, `short`, `version`

### `xml_lite`

XML parse to maps, escaping, tag building, tag stripping.

Functions: `escape`, `parse`, `strip_tags`, `tag`, `unescape`

### `yaml_lite`

YAML subset (flat + one nested level, lists) parse/dump.

Functions: `parse`, `stringify`

## Date & time

### `business_days`

Business-day addition and counting (Mon-Fri).

Functions: `add`, `between`, `is_business_day`, `next_business_day`

### `calendarx`

Month calendars, ISO weeks, quarters and month bounds.

Functions: `day_name`, `first_of_month`, `iso_week`, `last_of_month`, `month_calendar`, `month_name`, `quarter`, `weeks_in_year`

### `countdown`

Days until/since a date and past/today checks.

Functions: `between`, `days_until`, `human_until`, `is_past`, `is_today`

### `cron`

Cron expression matching, validation and description.

Functions: `describe`, `is_valid`, `matches`, `matches_at`

### `dates`

Date parse, arithmetic, weekday, age and formatting.

Functions: `add_days`, `age_years`, `day_of_year`, `days_in_month`, `diff_days`, `format`, `is_leap_year`, `is_weekend`, `month_name`, `next_weekday`, `parse`, `today`, `weekday`, `weekday_number`

### `durations`

Duration parsing, humanising and clock arithmetic.

Functions: `add_to_time`, `between`, `human`, `minutes_between`, `parse`, `to_seconds`

### `timestamps`

Unix timestamps, ISO conversion and relative time.

Functions: `from_iso`, `now`, `now_ms`, `relative`, `to_date`, `to_iso`

### `timezone_tools`

Fixed-offset zone conversion incl. WAT (Lagos).

Functions: `convert_hour`, `lagos_now`, `offset_hours`, `utc_now`, `zones`

## Finance & Nigeria

### `budgeting`

50/30/20 split, runway, savings rate and expense shares.

Functions: `daily_allowance`, `expense_shares`, `fifty_thirty_twenty`, `remaining`, `runway_months`, `savings_rate_percent`

### `crypto_math`

Sats, market cap, multiples, ladder proceeds, APY/APR.

Functions: `apr_to_apy`, `apy_to_apr`, `btc_to_sats`, `fdv`, `impermanent_loss_percent`, `ladder_proceeds`, `market_cap`, `multiple`, `sats_to_btc`

### `finance`

Interest, compounding, ROI, CAGR and savings goals.

Functions: `cagr_percent`, `compound`, `emergency_fund`, `future_value`, `inflation_adjust`, `present_value`, `roi_percent`, `rule_of_72_years`, `savings_goal_monthly`, `simple_interest`

### `forex`

FX conversion, pips, spread, lots and margin.

Functions: `convert`, `cross_rate`, `inverse_rate`, `lots_to_units`, `margin_required`, `mid_price`, `pips_between`, `spread_pips`

### `indicators`

SMA/EMA/RSI/MACD/Bollinger/ATR/VWAP and engulfing checks.

Functions: `atr`, `bollinger`, `ema`, `engulfing_bearish`, `engulfing_bullish`, `highest`, `lowest`, `macd`, `momentum`, `roc_percent`, `rsi`, `sma`, `vwap`

### `jamb`

JAMB totals, aggregate score and grade bands.

Functions: `aggregate`, `average`, `grade_band`, `is_valid_score`, `total`

### `loans`

Loan payment, total interest, amortisation schedule, payoff.

Functions: `monthly_payment`, `payoff_months`, `schedule`, `total_cost`, `total_interest`

### `naira`

Naira formatting/parsing, kobo conversion and compact amounts.

Functions: `compact`, `format`, `format_kobo`, `from_kobo`, `parse`, `to_kobo`, `words`

### `ng_phone`

Nigerian phone normalisation, validation and masking.

Functions: `format_local`, `is_valid`, `mask`, `network_prefix`, `normalize`

### `nigeria`

Nigerian states, capitals, geo-zones and fixed holidays.

Functions: `calling_code`, `capital`, `capitals`, `currency`, `fixed_holidays`, `geo_zones`, `is_state`, `state_count`, `states`

### `phone_intl`

E.164 checks, masking, WhatsApp and tel: links.

Functions: `digits`, `is_e164`, `mask`, `tel_link`, `whatsapp_link`

### `portfolio`

Portfolio value, weights, rebalancing and yield.

Functions: `dividend_yield`, `rebalance_trades`, `total_return_percent`, `value`, `weights`

### `risk`

VaR, Sharpe, max drawdown, profit factor and average R.

Functions: `average_r`, `consecutive_losses_probability`, `max_drawdown`, `profit_factor`, `sharpe`, `value_at_risk`, `win_rate`

### `tax`

Flat/progressive tax, VAT add/extract and withholding.

Functions: `effective_rate`, `flat`, `progressive`, `vat_add`, `vat_amount`, `vat_extract`, `withholding`

### `trading`

RR, position sizing, PnL, expectancy, Kelly and drawdown.

Functions: `breakeven_winrate`, `drawdown_percent`, `expectancy`, `kelly_fraction`, `percent_move`, `pip_value`, `pnl_long`, `pnl_short`, `position_units`, `recovery_percent`, `risk_amount`, `rr`, `sell_ladder`, `spread_cost`

### `waec`

WAEC grade points, credits, distinctions and aggregates.

Functions: `aggregate_best`, `credits_count`, `grade_point`, `grades`, `is_credit`, `is_distinction`

## Web & network

### `cidr`

CIDR network maths: hosts, broadcast, containment.

Functions: `broadcast`, `contains`, `first_host`, `host_count`, `last_host`, `netmask`, `network_address`, `prefix_length`, `usable_hosts`

### `cookies`

Cookie parsing, building and flag auditing.

Functions: `audit_flags`, `build`, `parse`, `stringify`

### `forms`

Form URL-encoding/decoding and multipart boundaries.

Functions: `decode`, `encode`, `field`, `multipart_boundary`

### `headers`

HTTP header parsing and security-header grading.

Functions: `content_type`, `get`, `parse`, `security_audit`, `stringify`

### `ipaddr`

IP address validation, private/loopback checks, int conversion.

Functions: `from_int`, `is_ipv4`, `is_ipv6`, `is_loopback`, `is_private`, `is_reserved`, `is_valid`, `to_int`, `version`

### `jwt_tools`

JWT decode/audit plus HS256 sign and verify.

Functions: `algorithm`, `audit`, `decode_header`, `decode_payload`, `is_expired`, `sign_hs256`, `verify_hs256`

### `mime`

MIME types by extension/filename and category checks.

Functions: `all`, `extension_for`, `from_extension`, `from_filename`, `is_image`, `is_text`

### `oauth_pkce`

OAuth PKCE verifier/challenge/state and auth URL building.

Functions: `auth_url`, `challenge`, `state`, `verifier`

### `ports`

Well-known ports, services and port-range parsing.

Functions: `common`, `is_valid`, `is_well_known`, `parse_range`, `port_for`, `service`

### `querystring`

Query string parse/stringify/get.

Functions: `get`, `parse`, `stringify`

### `robots_txt`

robots.txt parsing and building.

Functions: `build`, `parse`

### `rss`

RSS feed building and item-title extraction.

Functions: `build`, `parse_titles`

### `sitemap`

XML sitemap building and URL extraction.

Functions: `build`, `parse`

### `status_codes`

HTTP status meanings and categories.

Functions: `all`, `category`, `is_error`, `is_redirect`, `is_success`, `meaning`

### `url`

URL parsing, building, encoding and tracking-param stripping.

Functions: `add_param`, `build_query`, `decode`, `domain`, `encode`, `host`, `is_valid`, `join`, `parse`, `path`, `query_params`, `scheme`, `strip_tracking`, `subdomain`

### `user_agent`

User-Agent browser/OS/mobile/bot detection.

Functions: `is_bot`, `is_mobile`, `parse`

## Security

### `hashing`

MD5/SHA family/BLAKE2 digests and hash identification.

Functions: `algorithms`, `blake2b`, `blake2s`, `compare`, `hash`, `identify`, `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha3_256`, `sha512`

### `otp`

One-time numeric/alpha/alphanumeric codes and PINs.

Functions: `alpha`, `alphanumeric`, `numeric`, `pin`

### `passwords`

Password generation, strength, PBKDF2 hash and verify.

Functions: `entropy_bits`, `generate`, `hash`, `passphrase`, `strength`, `verify`

### `pentest` · **system** (not in sandbox)

Security assessment tools written in Xvn (authorized only).

### `sanitise`

HTML/SQL/filename/shell escaping and text cleaning.

Functions: `collapse_spaces`, `digits_only`, `filename`, `html`, `remove_control`, `shell_arg`, `sql_like`, `strip_tags`

### `secrets_scan`

Scan text for leaked keys/tokens (redacted findings).

Functions: `has_secrets`, `kinds`, `scan`

### `tokens`

Secure token/API-key/session generation and masking.

Functions: `api_key`, `bytes`, `compare`, `hex`, `mask`, `session_id`, `urlsafe`

### `totp`

TOTP authenticator secrets, codes, verify and otpauth URIs.

Functions: `code`, `secret`, `uri`, `verify`

### `validation`

Email/URL/username/card/IP/color/date validators.

Functions: `credit_card`, `date_iso`, `email`, `hex_color`, `ipv4`, `length_between`, `one_of`, `required`, `slug`, `strong_password`, `url`, `username`

## Files & system

### `archive` · **system** (not in sandbox)

In-memory zip and tar.gz creation and extraction.

Functions: `tar_gz_bytes`, `untar_gz_bytes`, `unzip_bytes`, `zip_bytes`, `zip_list`

### `config` · **system** (not in sandbox)

Load/save JSON, INI and .env config files.

Functions: `get`, `load_env`, `load_ini`, `load_json`, `save_json`

### `directory` · **system** (not in sandbox)

List/glob/walk directories, copy/move/remove, total size.

Functions: `chdir`, `copy`, `cwd`, `dirs`, `files`, `glob`, `list`, `mkdir`, `move`, `remove_file`, `total_size`, `walk`

### `environment` · **system** (not in sandbox)

Environment variables: get/set/has/PATH/home/user.

Functions: `all`, `get`, `has`, `home`, `path_entries`, `set`, `shell`, `user`

### `fileinfo` · **system** (not in sandbox)

File existence, size, read/write text and bytes, hashing.

Functions: `append_text`, `created`, `exists`, `is_dir`, `is_file`, `line_count`, `modified`, `read_bytes`, `read_lines`, `read_text`, `sha256`, `size`, `size_human`, `write_bytes`, `write_text`

### `logging` · **system** (not in sandbox)

Timestamped info/warn/error/debug log lines.

Functions: `debug`, `error`, `format`, `info`, `warn`

### `paths` · **system** (not in sandbox)

Path joining, splitting, extensions and normalisation.

Functions: `absolute`, `basename`, `dirname`, `expand`, `extension`, `home`, `is_absolute`, `join`, `normalize`, `relative`, `stem`, `with_extension`

### `platform_info` · **system** (not in sandbox)

OS, machine, CPU count and Python version info.

Functions: `cpu_count`, `hostname`, `is_linux`, `is_macos`, `is_windows`, `machine`, `processor`, `python_version`, `release`, `system`

### `process` · **system** (not in sandbox)

Run subprocesses (argv list), pid and which lookup.

Functions: `pid`, `run`, `which`

### `tempfiles` · **system** (not in sandbox)

Temporary files/directories and unique names.

Functions: `make_temp_dir`, `make_temp_file`, `temp_dir`, `unique_name`

## Science & life

### `astronomy`

Light-years, AU, moon phase and escape velocity.

Functions: `au_to_km`, `escape_velocity_kmh`, `km_to_light_years`, `light_years_to_km`, `moon_age_days`, `moon_phase_name`, `planets`

### `barcode`

EAN/UPC/ISBN check digits and card brand detection.

Functions: `card_brand`, `credit_card_valid`, `ean13_check_digit`, `ean13_valid`, `isbn10_valid`, `isbn13_valid`, `upc_valid`

### `blood`

Blood-type donor/recipient compatibility.

Functions: `can_donate_to`, `can_receive_from`, `is_universal_donor`, `is_universal_recipient`, `types`

### `chemistry`

Molar mass, moles, pH and element masses.

Functions: `element_mass`, `elements`, `h_concentration`, `is_acid`, `is_base`, `molar_mass`, `moles`, `ph`

### `chess`

Piece values, material count and square helpers.

Functions: `files`, `is_valid_square`, `material`, `piece_value`, `square_color`, `starting_fen`

### `colors`

Hex/RGB/HSL conversion, lighten/darken/mix, contrast ratio.

Functions: `contrast_ratio`, `darken`, `hex_to_rgb`, `hsl_to_rgb`, `is_dark`, `lighten`, `luminance`, `mix`, `named`, `rgb_to_hex`, `rgb_to_hsl`

### `cooking`

Kitchen volume conversions, recipe scaling, oven temps.

Functions: `cups_to_ml`, `ml_to_cups`, `oven_c_to_f`, `oven_f_to_c`, `rice_water_ratio`, `scale_recipe`, `tbsp_to_ml`, `tsp_to_ml`

### `currency`

Currency symbols, formatting and conversion helpers.

Functions: `codes`, `convert`, `convert_via_usd`, `format`, `round_to_cash`, `symbol`

### `email_tools`

Email parse, mask, plus-addressing and mailto links.

Functions: `domain`, `is_valid`, `local_part`, `mailto`, `mask`, `normalize`, `plus_address`, `strip_plus_tag`

### `emoji`

Emoji shortcodes, counting and stripping.

Functions: `count`, `get`, `names`, `replace_shortcodes`, `strip`

### `games`

Dice, coin, shuffle, cards/dealing and random choice.

Functions: `choice`, `coin_flip`, `deal`, `deck`, `dice_roll`, `random_float`, `random_int`, `sample`, `seed`, `shuffle`, `weighted_choice`

### `geography`

Earth distance/bearing/destination and travel maths.

Functions: `bearing_deg`, `continent_of_nigeria`, `destination`, `distance_miles`, `eta_hours`, `haversine_km`, `hemisphere`, `speed_kmh`

### `health`

BMI, BMR, water, heart-rate and calorie estimates.

Functions: `bmi`, `bmi_category`, `bmr_female`, `bmr_male`, `calories_burned`, `ideal_weight_range`, `max_heart_rate`, `target_heart_rate`, `water_litres`

### `music_theory`

Scales, chords, MIDI/frequency and BPM timing.

Functions: `bar_duration_seconds`, `beats_per_bar_ms`, `bpm_to_ms_per_beat`, `major_chord`, `major_scale`, `midi_to_frequency`, `midi_to_note`, `minor_chord`, `minor_scale`, `note_frequency`, `notes`

### `name_tools`

Initials, first/last name, greetings and usernames.

Functions: `first_name`, `greeting`, `initials`, `last_name`, `sort_key`, `title_case`, `username_from`

### `physics`

Motion, energy, momentum, electricity and waves.

Functions: `acceleration`, `density`, `force`, `free_fall_distance`, `kinetic_energy`, `momentum`, `ohm_current`, `ohm_voltage`, `potential_energy`, `power_electrical`, `pressure`, `projectile_range`, `velocity`, `wave_speed`

### `sizes`

Shoe size conversions and clothing size from chest.

Functions: `clothing_from_chest_cm`, `cm_to_shoe_eu`, `shoe_eu_to_uk`, `shoe_eu_to_us_men`, `shoe_uk_to_eu`, `shoe_us_men_to_eu`

### `sports`

League points, win %, pace and batting stats.

Functions: `batting_average`, `goal_difference`, `league_points`, `pace_min_per_km`, `points_per_game`, `speed_kmh`, `strike_rate`, `win_percent`

### `sudoku`

Sudoku grid validity, solved and empty-cell checks.

Functions: `empty_cells`, `is_solved`, `is_valid_grid`

### `weather`

Heat index, wind chill, dew point, Beaufort and UV bands.

Functions: `beaufort`, `dew_point_c`, `heat_index_c`, `rain_category`, `uv_category`, `wind_chill_c`

### `zodiac`

Star sign, element and Chinese zodiac animal.

Functions: `chinese_animal`, `element`, `from_date`, `sign`

## Developer tools

### `ascii_art`

Banners, boxes, underlines and Markdown tables.

Functions: `banner`, `box`, `table`, `underline`

### `assertions`

assert_true/equal/contains/close/raises helpers.

Functions: `assert_close`, `assert_contains`, `assert_equal`, `assert_false`, `assert_not_equal`, `assert_raises`, `assert_true`

### `benchmarking`

Time a function over N runs or once with result.

Functions: `bench`, `time_once`

### `circuit_breaker`

Circuit breaker that opens after repeated failures.

Functions: `call`, `new`, `reset`, `state`

### `cli_args`

Parse --flag=value, --flag value and short flags.

Functions: `get`, `has_flag`, `parse`

### `diff`

Unified diffs, similarity ratio and changed-line counts.

Functions: `changed_lines`, `similarity`, `unified`, `word_diff`

### `events`

Simple event bus: on/emit/off/listeners.

Functions: `emit`, `listeners`, `new`, `off`, `on`

### `faker`

Fake Nigerian names, emails, phones, cities and sentences.

Functions: `boolean`, `city`, `company`, `email`, `first_name`, `full_name`, `integer`, `last_name`, `phone_ng`, `seed`, `sentence`, `uuid`

### `feature_flags`

Feature toggles and deterministic percentage rollout.

Functions: `disable`, `enable`, `enabled_list`, `is_enabled`, `new`, `rollout`

### `glob_match`

Shell-style glob pattern matching and filtering.

Functions: `filter`, `match`, `translate`

### `memoize`

Memoise a function by its arguments.

Functions: `cache_size`, `clear`, `wrap`

### `pagination`

Page slicing with total/pages/has_next metadata.

Functions: `offset`, `page`, `page_count`, `slice`

### `progress`

Progress bars, percent, spinner frames and ETA.

Functions: `bar`, `eta_seconds`, `percent`, `spinner_frame`

### `rate_limit`

Sliding-window rate limiter bucket.

Functions: `allow`, `new`, `remaining`, `reset`

### `retry`

Retry with exponential backoff delays.

Functions: `backoff_delays`, `retry`

### `schema`

Validate maps against type/required/min/max rules.

Functions: `is_valid`, `validate`

### `state_machine`

Finite state machine with guarded transitions.

Functions: `can`, `events`, `new`, `send`, `state`

### `template`

Render {{placeholder}} templates from maps.

Functions: `placeholders`, `render`, `render_dollar`

### `testing`

Tiny test runner returning pass/fail reports.

Functions: `run`, `summary`
