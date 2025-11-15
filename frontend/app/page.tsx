import Link from 'next/link';
import UnicornScene from 'unicornstudio-react/next';

export default function MyComponent() {
  return (
    <>
      <Link href="/zeus">
        <UnicornScene
          jsonFilePath="/lightning.json"
          width="100%"
          height="48rem"
          scale={0.8}
          dpi={2}
        />
      </Link>
    </>
  );
}
