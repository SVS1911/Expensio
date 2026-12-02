export default function HeroOrbit() {
  const dots = [
    { name: "one", track: "outer", delay: "0s" },
    { name: "two", track: "middle", delay: "-3s" },
    { name: "three", track: "inner", delay: "-2s" },
    { name: "four", track: "outer", delay: "-5s" },
    { name: "five", track: "middle", delay: "-7s" },
    { name: "six", track: "inner", delay: "-5s" },
    { name: "seven", track: "outer", delay: "-9s" },
    { name: "eight", track: "middle", delay: "-2s" },
    { name: "nine", track: "inner", delay: "-1s" },
    { name: "ten", track: "outer", delay: "-13s" },
    { name: "eleven", track: "middle", delay: "-10s" }
  ];

  return (
    <div className="hero-orbit" aria-hidden="true">
      {dots.map(({ name, track, delay }) => (
        <span key={name} className={`orbit-track orbit-track-${track} dot-${name}`} style={{ "--orbit-delay": delay }}>
          <span className="orbit-dot"><span className="orbit-dot-core" /></span>
        </span>
      ))}
      <span className="orbit-ring ring-one" />
      <span className="orbit-ring ring-two" />
      <span className="orbit-ring ring-three" />
      <span className="orbit-center">₹</span>
    </div>
  );
}
