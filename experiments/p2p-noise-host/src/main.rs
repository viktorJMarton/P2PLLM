//! Development probe: TCP/Noise/Yamux only, with pinned outbound peer identity.
//! Ping and the isolated public square fixture accept no personal data.

use libp2p::{
    noise, ping,
    swarm::{dial_opts::DialOpts, SwarmEvent},
    tcp, yamux, Multiaddr, PeerId, Swarm, SwarmBuilder,
};
use std::{error::Error, time::Duration};

mod square;

type Result<T> = std::result::Result<T, Box<dyn Error>>;

fn build() -> Result<Swarm<ping::Behaviour>> {
    Ok(SwarmBuilder::with_new_identity()
        .with_tokio()
        .with_tcp(
            tcp::Config::default(),
            noise::Config::new,
            yamux::Config::default,
        )?
        .with_behaviour(|_| {
            ping::Behaviour::new(ping::Config::new().with_timeout(Duration::from_secs(3)))
        })?
        .build())
}

async fn listen(address: Multiaddr) -> Result<()> {
    let mut swarm = build()?;
    swarm.listen_on(address)?;
    let id = *swarm.local_peer_id();
    // Bounded development listener, not a discovery or long-running service.
    match tokio::time::timeout(Duration::from_secs(20), async {
        while let Some(event) = swarm.next().await {
            match event {
                SwarmEvent::NewListenAddr { address, .. } => println!("LISTEN {address} {id}"),
                SwarmEvent::ListenerError { error, .. } => return Err(error.into()),
                SwarmEvent::ListenerClosed { reason, .. } => {
                    reason?;
                    return Err("listener closed before the probe expired".into());
                }
                _ => {}
            }
        }
        Err("swarm stopped before the probe expired".into())
    })
    .await
    {
        Ok(result) => result,
        Err(_) => Ok(()), // Normal end of the bounded probe lifetime.
    }
}

async fn probe(address: Multiaddr, expected: PeerId) -> Result<()> {
    let mut swarm = build()?;
    swarm.dial(DialOpts::peer_id(expected).addresses(vec![address]).build())?;
    tokio::time::timeout(Duration::from_secs(8), async {
        loop {
            match swarm.next().await {
                Some(SwarmEvent::Behaviour(ping::Event {
                    peer,
                    result: Ok(_),
                    ..
                })) if peer == expected => {
                    println!("AUTHENTICATED_PING {peer}");
                    return Ok(());
                }
                Some(SwarmEvent::OutgoingConnectionError { error, .. }) => {
                    return Err(error.into());
                }
                None => return Err("swarm stopped without a verified ping".into()),
                _ => {}
            }
        }
    })
    .await?
}

use libp2p::futures::StreamExt;

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [cmd, addr] if cmd == "listen" => listen(addr.parse()?).await,
        [cmd, addr, peer] if cmd == "probe" => probe(addr.parse()?, peer.parse()?).await,
        [cmd, addr] if cmd == "square-listen" => square::server(addr.parse()?).await,
        [cmd, value] if cmd == "square-probe" => square::client(value.parse()?).await,
        [cmd] if cmd == "fresh-peer-id" => {
            println!("{}", build()?.local_peer_id());
            Ok(())
        }
        _ => Err("usage: p2p-noise-host listen <multiaddr> | probe <multiaddr> <expected-peer-id> | fresh-peer-id | square-listen <multiaddr> | square-probe <number>".into()),
    }
}
