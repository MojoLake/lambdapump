'use client';

import type {
  AnchorHTMLAttributes,
  ButtonHTMLAttributes,
  PropsWithChildren,
} from 'react';
import styles from './Button.module.css';

type ButtonVariants = 'primary' | 'ghost';

type BaseProps = {
  variant?: ButtonVariants;
};

type NativeButtonProps = PropsWithChildren<
  ButtonHTMLAttributes<HTMLButtonElement> & BaseProps & { href?: undefined }
>;

type AnchorButtonProps = PropsWithChildren<
  AnchorHTMLAttributes<HTMLAnchorElement> & BaseProps & { href: string }
>;

export type ButtonProps = NativeButtonProps | AnchorButtonProps;

export function Button(props: ButtonProps) {
  const { children, className, variant = 'primary', ...rest } = props;
  const variantClass = variant === 'ghost' ? styles.ghost : styles.primary;
  const composedClassName = [styles.button, variantClass, className].filter(Boolean).join(' ');

  if ('href' in rest && rest.href) {
    const { href, ...anchorRest } = rest as AnchorButtonProps;

    return (
      <a className={composedClassName} href={href} {...anchorRest}>
        {children}
      </a>
    );
  }

  const { type = 'button', ...nativeRest } = rest as NativeButtonProps;

  return (
    <button className={composedClassName} type={type} {...nativeRest}>
      {children}
    </button>
  );
}

export function GetStartedButton() {
  const handleClick = () => {
    console.log('[ui] Get Started clicked');
  };

  return (
    <Button onClick={handleClick}>
      Get Started
    </Button>
  );
}
