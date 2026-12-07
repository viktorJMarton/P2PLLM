//! One public lab operation over a distinct Noise-authenticated protocol.

use async_trait::async_trait;
use libp2p::{
    allow_block_list::{AllowedPeers, Behaviour as AllowList, NotAllowed},
    futures::{AsyncRead, AsyncReadExt, AsyncWrite, AsyncWriteExt, StreamExt},
    identity::Keypair,
    multiaddr::Protocol,
    noise, request_response as rr,
    swarm::{dial_opts::DialOpts, ListenError, NetworkBehaviour, SwarmEvent},
    tcp, yamux, Multiaddr, PeerId, StreamProtocol, Swarm, SwarmBuilder,
};
use std::{
    io::{self, BufRead},
    time::Duration,
};

use super::Result;

const PROTOCOL: StreamProtocol = StreamProtocol::new("/p2pllm/dev-square/1");
const MAX_INPUT: u16 = 10_000;
const MAX_PAIRING_BYTES: u64 = 512;

fn lab_address(address: &Multiaddr, allow_ephemeral_port: bool) -> Result<()> {
    // Limit this lab to explicit loopback or RFC1918 IPv4 on known devices.
    // A private address is not proof of authorization or network isolation.
    let mut parts = address.iter();
    match (parts.next(), parts.next(), parts.next()) {
        (Some(Protocol::Ip4(ip)), Some(Protocol::Tcp(port)), None)
            if (ip.is_loopback() || ip.is_private()) && (allow_ephemeral_port || port != 0) =>
        {
            Ok(())
        }
        _ => Err("expected explicit private IPv4/TCP lab address".into()),
    }
}

fn read_pairing_line(source: impl BufRead) -> Result<String> {
    let mut input = io::Read::take(source, MAX_PAIRING_BYTES + 1);
    let mut line = String::new();
    let n = input.read_line(&mut line)?;
    if n == 0 || n as u64 > MAX_PAIRING_BYTES {
        return Err("missing or oversized local pairing configuration".into());
    }
    Ok(line)
}

#[derive(Clone, Default)]
struct SquareCodec;

async fn exact<const N: usize>(source: &mut (impl AsyncRead + Unpin)) -> io::Result<[u8; N]> {
    let mut bytes = [0; N];
    source.read_exact(&mut bytes).await?;
    if source.read(&mut [0]).await? != 0 {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "trailing bytes"));
    }
    Ok(bytes)
}

#[async_trait]
impl rr::Codec for SquareCodec {
    type Protocol = StreamProtocol;
    type Request = u16;
    type Response = u32;

    async fn read_request<T>(&mut self, _: &StreamProtocol, io: &mut T) -> io::Result<u16>
    where
        T: AsyncRead + Unpin + Send,
    {
        let n = u16::from_be_bytes(exact(io).await?);
        if n > MAX_INPUT {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "input out of range",
            ));
        }
        Ok(n)
    }

    async fn read_response<T>(&mut self, _: &StreamProtocol, io: &mut T) -> io::Result<u32>
    where
        T: AsyncRead + Unpin + Send,
    {
        Ok(u32::from_be_bytes(exact(io).await?))
    }

    async fn write_request<T>(
        &mut self,
        _: &StreamProtocol,
        io: &mut T,
        value: u16,
    ) -> io::Result<()>
    where
        T: AsyncWrite + Unpin + Send,
    {
        io.write_all(&value.to_be_bytes()).await
    }

    async fn write_response<T>(
        &mut self,
        _: &StreamProtocol,
        io: &mut T,
        value: u32,
    ) -> io::Result<()>
    where
        T: AsyncWrite + Unpin + Send,
    {
        io.write_all(&value.to_be_bytes()).await
    }
}

#[derive(NetworkBehaviour)]
struct Square {
    allowed: AllowList<AllowedPeers>,
    work: rr::Behaviour<SquareCodec>,
}

fn build(key: Keypair, expected: PeerId, support: rr::ProtocolSupport) -> Result<Swarm<Square>> {
    let mut allowed = AllowList::<AllowedPeers>::default();
    allowed.allow_peer(expected);
    let work = rr::Behaviour::new(
        [(PROTOCOL, support)],
        rr::Config::default()
            .with_request_timeout(Duration::from_secs(3))
            .with_max_concurrent_streams(1),
    );
    Ok(SwarmBuilder::with_existing_identity(key)
        .with_tokio()
        .with_tcp(
            tcp::Config::default(),
            noise::Config::new,
            yamux::Config::default,
        )?
        .with_behaviour(|_| Square { allowed, work })?
        .build())
}

// The operator exchanges only public PeerIds over a pre-existing trusted
// channel. Fresh keys stay in the local process and are never saved.
fn rendezvous() -> Result<(Keypair, String)> {
    let key = Keypair::generate_ed25519();
    println!("PEER {}", key.public().to_peer_id());
    Ok((key, read_pairing_line(io::stdin().lock())?))
}

pub async fn server(address: Multiaddr) -> Result<()> {
    lab_address(&address, true)?;
    let (key, pin) = rendezvous()?;
    let expected: PeerId = pin.trim().parse()?;
    let mut swarm = build(key, expected, rr::ProtocolSupport::Inbound)?;
    swarm.listen_on(address)?;
    tokio::time::timeout(Duration::from_secs(30), async {
        let mut pending = None;
        let mut sent = false;
        let mut denial_reported = false;
        while let Some(event) = swarm.next().await {
            match event {
                SwarmEvent::NewListenAddr { address, .. } => println!("READY {address}"),
                SwarmEvent::IncomingConnectionError {
                    error: ListenError::Denied { cause },
                    ..
                } if !denial_reported && cause.downcast_ref::<NotAllowed>().is_some() => {
                    // After Noise authentication: record the typed local authorization
                    // decision, not a generic transport failure or the rejected identity.
                    println!("UNLISTED_IDENTITY_DENIED");
                    denial_reported = true;
                }
                SwarmEvent::Behaviour(SquareEvent::Work(rr::Event::Message {
                    peer,
                    connection_id,
                    message:
                        rr::Message::Request {
                            request_id,
                            request,
                            channel,
                        },
                    ..
                })) if peer == expected && pending.is_none() => {
                    let result = u32::from(request).pow(2);
                    swarm
                        .behaviour_mut()
                        .work
                        .send_response(channel, result)
                        .map_err(|_| "response stream closed")?;
                    pending = Some((request_id, connection_id));
                }
                SwarmEvent::Behaviour(SquareEvent::Work(rr::Event::ResponseSent {
                    peer,
                    request_id,
                    connection_id,
                })) if peer == expected && pending == Some((request_id, connection_id)) => {
                    // ResponseSent is a stream event, not an assurance the
                    // muxer delivered all bytes. Keep polling until peer exit.
                    sent = true;
                }
                SwarmEvent::ConnectionClosed {
                    peer_id,
                    connection_id,
                    ..
                } if peer_id == expected && pending.is_some_and(|(_, id)| connection_id == id) => {
                    if !sent {
                        return Err("peer disconnected before the response was sent".into());
                    }
                    println!("SERVED");
                    return Ok(());
                }
                SwarmEvent::ListenerError { error, .. } => return Err(error.into()),
                _ => {}
            }
        }
        Err("swarm stopped without serving a job".into())
    })
    .await?
}

pub async fn client(input: u16) -> Result<()> {
    if input > MAX_INPUT {
        return Err("input out of range".into());
    }
    let (key, pin) = rendezvous()?;
    let (peer, address) = pin
        .trim()
        .split_once(' ')
        .ok_or("expected peer-id and multiaddr")?;
    let expected: PeerId = peer.parse()?;
    let address = address.parse()?;
    lab_address(&address, false)?;
    let mut swarm = build(key, expected, rr::ProtocolSupport::Outbound)?;
    swarm.dial(DialOpts::peer_id(expected).addresses(vec![address]).build())?;
    tokio::time::timeout(Duration::from_secs(8), async {
        let mut pending = None;
        while let Some(event) = swarm.next().await {
            match event {
                SwarmEvent::ConnectionEstablished { peer_id, .. }
                    if peer_id == expected && pending.is_none() =>
                {
                    pending = Some(swarm.behaviour_mut().work.send_request(&expected, input));
                }
                SwarmEvent::Behaviour(SquareEvent::Work(rr::Event::Message {
                    peer,
                    message:
                        rr::Message::Response {
                            request_id,
                            response,
                        },
                    ..
                })) if peer == expected && pending == Some(request_id) => {
                    if response != u32::from(input).pow(2) {
                        return Err("unexpected synthetic result".into());
                    }
                    println!("SQUARE_OK {response}");
                    return Ok(());
                }
                SwarmEvent::Behaviour(SquareEvent::Work(rr::Event::OutboundFailure {
                    error,
                    ..
                })) => return Err(error.into()),
                SwarmEvent::OutgoingConnectionError { error, .. } => return Err(error.into()),
                _ => {}
            }
        }
        Err("swarm stopped without a verified result".into())
    })
    .await?
}

#[cfg(test)]
mod tests {
    use super::*;
    use libp2p::futures::io::Cursor;
    use rr::Codec;

    #[test]
    fn restricts_the_synthetic_lab_address_before_network_io() {
        for valid in [
            "/ip4/127.0.0.1/tcp/4100",
            "/ip4/10.0.0.2/tcp/4100",
            "/ip4/172.31.0.3/tcp/4100",
            "/ip4/192.168.9.4/tcp/4100",
        ] {
            assert!(lab_address(&valid.parse().unwrap(), false).is_ok());
        }
        for invalid in [
            "/ip4/0.0.0.0/tcp/4100",
            "/ip4/192.0.2.1/tcp/4100",
            "/ip4/169.254.1.2/tcp/4100",
            "/ip6/::1/tcp/4100",
            "/dns4/localhost/tcp/4100",
            "/ip4/127.0.0.1/udp/4100",
            "/ip4/127.0.0.1/tcp/4100/ws",
        ] {
            assert!(lab_address(&invalid.parse().unwrap(), true).is_err());
            assert!(lab_address(&invalid.parse().unwrap(), false).is_err());
        }
        let dynamic: Multiaddr = "/ip4/127.0.0.1/tcp/0".parse().unwrap();
        assert!(lab_address(&dynamic, true).is_ok());
        assert!(lab_address(&dynamic, false).is_err());
    }

    #[test]
    fn bounds_pairing_input_even_without_a_newline() {
        let mut endless = io::Cursor::new(vec![b'x'; 65_536]);
        assert!(read_pairing_line(&mut endless).is_err());
        assert_eq!(endless.position(), MAX_PAIRING_BYTES + 1);
        assert!(read_pairing_line(io::Cursor::new([])).is_err());
        assert!(read_pairing_line(io::Cursor::new([b'x'; 512])).is_ok());
        assert_eq!(
            read_pairing_line(io::Cursor::new(b"peer\n")).unwrap(),
            "peer\n"
        );
    }

    #[tokio::test]
    async fn rejects_truncated_trailing_and_out_of_range_requests() {
        let mut codec = SquareCodec;
        for bytes in [vec![0], vec![0, 7, 0], 10_001u16.to_be_bytes().to_vec()] {
            assert!(codec
                .read_request(&PROTOCOL, &mut Cursor::new(bytes))
                .await
                .is_err());
        }
        assert_eq!(
            codec
                .read_request(&PROTOCOL, &mut Cursor::new([0, 7]))
                .await
                .unwrap(),
            7
        );
    }

    #[tokio::test]
    async fn requires_exact_result_length() {
        let mut codec = SquareCodec;
        for bytes in [vec![0, 0, 0], vec![0, 0, 0, 49, 0]] {
            assert!(codec
                .read_response(&PROTOCOL, &mut Cursor::new(bytes))
                .await
                .is_err());
        }
        assert_eq!(
            codec
                .read_response(&PROTOCOL, &mut Cursor::new([0, 0, 0, 49]))
                .await
                .unwrap(),
            49
        );
    }
}
