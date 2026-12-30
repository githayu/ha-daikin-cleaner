# Daikin Cleaner (MCK70Y)

ダイキンの加湿空気清浄機を Home Assistant で見たり操作したりするための、非公式のカスタム統合です。状態は LAN から 30 秒ごとに読み、操作はダイキンのクラウドに送ります。

> [!WARNING]
> ダイキンとは関係のない個人のプロジェクトです。ダイキンが公開していない API を使うため、予告なく動かなくなる可能性があります。Daikin Smart APP の利用許諾書を確認したうえで、自分のアカウントと機器に限って、自己責任で使ってください。

## 確認した環境

| 項目 | 内容 |
|---|---|
| 空気清浄機 | MCK70Y-W (ファームウェア 3.15.0、3.18.0) |
| Home Assistant | 2026.12 (Container) |

登録できるのは 1 台だけです。

## 使えるもの

| 種類 | 内容 |
|---|---|
| ファン | 電源とモード (通常・おまかせ・節電・花粉・のど・はだ・サーキュレーター) |
| セレクト | 風量、加湿 |
| センサー | 室温、湿度、PM2.5、ほこり、ニオイ、フィルター、給水、エラーコード |

## 入れ方

「設定」→「Marketplace」の「Add from link」に `https://github.com/githayu/ha-daikin-cleaner` を入れて追加し、ダウンロードします (GitHub へのサインインが要ります)。手で入れる場合は、`custom_components/daikin_cleaner` を Home Assistant の設定フォルダの `custom_components` に置きます。

どちらの場合も Home Assistant を再起動し、「設定」→「デバイスとサービス」→「統合を追加」で「Daikin Cleaner (MCK70Y)」を選びます。

## 設定に要る値

| 項目 | 内容 |
|---|---|
| 空気清浄機の LAN のアドレス | ルーターで調べた IP アドレス |
| クライアント ID・クライアントシークレット | アプリがログイン直後に送る `POST /dsioti/oauth2/token` の `client_id`・`client_secret` |
| リフレッシュトークン | 同じ通信の応答の `refresh_token` |
| 端末 ID・ポート | アプリで設定を変えたときの `GET /cleaner/set_control_info` の `terminalid`・`port` |

これらの値があれば、自分の空気清浄機を操作できてしまいます。Issue などに貼らないでください。

## 参考にした資料

- [nasshu2916/DAIKIN-API](https://github.com/nasshu2916/DAIKIN-API)
- [dylannlaw/homebridge-daikin-air-purifier](https://github.com/dylannlaw/homebridge-daikin-air-purifier)

## ライセンス

[MIT](LICENSE)
