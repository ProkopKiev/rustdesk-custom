use hbb_common::config::Config;

#[test]
fn locked_server_options_ignore_writes() {
    for (key, expected) in [
        ("custom-rendezvous-server", "rust.prokop.pp.ua"),
        ("relay-server", ""),
        ("api-server", ""),
    ] {
        Config::set_option(key.to_string(), "evil.example.com".to_string());
        assert_eq!(Config::get_option(key), expected, "get_option({key})");
        assert_eq!(
            Config::get_options().get(key).map(String::as_str),
            Some(expected),
            "get_options()[{key}]"
        );
    }

    let orig = Config::get_option("key");
    assert_eq!(orig, "4cAMV9ADZnJIwxJ2PdU4J7mvXxc+SP+fTfrfQERgzKA=");
    Config::set_option("key".to_string(), "AAAA".to_string());
    assert_eq!(Config::get_option("key"), orig, "key must stay locked");

    // bulk write path
    let mut opts = Config::get_options();
    opts.insert("custom-rendezvous-server".into(), "evil.example.com".into());
    opts.insert("key".into(), "AAAA".into());
    Config::set_options(opts);
    assert_eq!(Config::get_option("custom-rendezvous-server"), "rust.prokop.pp.ua");
    assert_eq!(Config::get_option("key"), orig);
}
